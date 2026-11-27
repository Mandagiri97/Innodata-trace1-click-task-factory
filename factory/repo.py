"""Repo stage: clone/checkout the fixed commit, baseline check, regression-test ID collection."""
from __future__ import annotations
import ast, json, subprocess
from pathlib import Path
from . import config


def sh(cmd, cwd=None, check=True) -> str:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(cmd)}\n{r.stdout}\n{r.stderr}")
    return r.stdout.strip()


def ensure_clone(dest: Path | None = None) -> Path:
    dest = Path(dest or config.WORKDIR / "click")
    if not (dest / ".git").exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        sh(["git", "clone", config.REPO_URL, str(dest)])
    sh(["git", "checkout", "--quiet", config.BASE_COMMIT], cwd=dest)
    head = sh(["git", "rev-parse", "HEAD"], cwd=dest)
    if head != config.BASE_COMMIT:
        raise RuntimeError(f"HEAD {head} != BASE_COMMIT {config.BASE_COMMIT}")
    return dest


def collect_static_ids(tests_dir: Path, exclude_prefix: str = "test_feature_") -> list[str]:
    """Function-level pytest node IDs found statically (a parametrized test matches 'id[...]').

    Used as the regression list. `python cli.py baseline` replaces it with the IDs that
    really passed in Docker at the base commit.
    """
    tests_dir = Path(tests_dir)
    ids: set[str] = set()
    for f in sorted(tests_dir.rglob("*.py")):
        if not (f.name.startswith("test_") or f.name.endswith("_test.py")) or f.name.startswith(exclude_prefix):
            continue
        rel = "tests/" + f.relative_to(tests_dir).as_posix()
        for node in ast.parse(f.read_text()).body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
                ids.add(f"{rel}::{node.name}")
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                ids.update(f"{rel}::{node.name}::{m.name}" for m in node.body
                           if isinstance(m, ast.FunctionDef) and m.name.startswith("test"))
    return sorted(ids)


def baseline_in_docker(repo: Path) -> dict:
    """Build the base image and run the FULL suite once; save passing IDs (pass_to_pass source)."""
    from .package import dockerfile_text
    ctx = config.WORKDIR / "baseline_ctx"
    ctx.mkdir(parents=True, exist_ok=True)
    (ctx / "Dockerfile").write_text(dockerfile_text())
    sh(["docker", "build", "-t", "click-baseline", str(ctx)])
    out = config.RESULTS_DIR / "baseline"
    out.mkdir(parents=True, exist_ok=True)
    sh("docker", "run", "--rm", "-t", "-e", "PAGER=cat", "-e", "TERM=dumb",
     "-v", f"{out}:/out", "click-baseline", "python", "-m", "pytest", "-q",
     "-p", "no:cacheprovider", "--junitxml=/out/junit.xml", check=False)
    sys_path = Path(__file__).parent / "templates" / "grade.py"
    import importlib.util
    spec = importlib.util.spec_from_file_location("grade", sys_path); g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    res = g.parse_junit(out / "junit.xml", Path(repo))
    passed = sorted(k for k, v in res.items() if v == "passed")
    failed = sorted(k for k, v in res.items() if v == "failed")
    data = {"base_commit": config.BASE_COMMIT, "passed": len(passed), "failed": failed, "passed_ids": passed}
    (config.RESULTS_DIR / "baseline.json").write_text(json.dumps(data, indent=1))
    if failed:
        raise RuntimeError(f"Baseline not green: {len(failed)} failing tests, see results/baseline.json")
    return data

