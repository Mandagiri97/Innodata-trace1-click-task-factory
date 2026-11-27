"""Validate stage.

* "harbor_run" - the official nop / oracle checks (needs Docker + harbor on PATH).
* "local_check" - fast Docker-free pre-flight (feature tests only): they must fail on the untouched repo
  and pass after the reference patch. Used to filter bad tasks before
  the slow Harbor run and as the oracle for mutation testing.
"""

from __future__ import annotations
import importlib.util, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from . import config

TOOLS = config.ROOT / "tools" / "mini_pytest.py"


def _grade():
    spec = importlib.util.spec_from_file_location("grade", Path(__file__).parent / "templates" / "grade.py")
    m = importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

def have_pytest() -> bool:
    """True only for real pytest (the mini_pytest stub module has no __version__)."""
    try:
        import pytest
    except ImportError:
        return False
    return hasattr(pytest, "__version__")


def run_tests(repo: Path, files: List[str], timeout: int = 120) -> dict:
    """Run feature test files in `repo` -> {node_id: 'passed'|'failed'}.pytest if present, else mini runner."""
    env = {**os.environ,"PYTHONPATH": str(Path(repo) / "src"),"PYTHONDONTWRITEBYTECODE": "1",}
    try:
        if have_pytest():
            junit = Path(repo) / ".junit.xml"
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "-p",
                    "no:cacheprovider",
                    f"--junitxml={junit}",
                    *files,
                ],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return (
                _grade().parse_junit(junit, Path(repo))
                if junit.exists()
                else {}
            )

        r = subprocess.run(
            [sys.executable, str(TOOLS), *files],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {f"__timeout_{f}": "failed" for f in files}

    out = {}
    for line in r.stdout.splitlines():
        if line.startswith(("PASSED ", "FAILED ")):
            kind, node = line.split(" ", 1)
            out[node] = kind.lower()

    return out or {f"__crash_{f}": "failed" for f in files}


def prepare_repo(base_repo: Path, task_dir: Path, apply_patch: bool) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="vt_"))
    shutil.copytree(base_repo, tmp / "repo",ignore=shutil.ignore_patterns(".git", "__pycache__", ".venv"))
    repo = tmp / "repo"

    for f in (task_dir / "tests").glob("test_feature_*.py"):
        shutil.copy(f, repo / "tests" / f.name)

    if apply_patch:
        subprocess.run(
            [
                "git",
                "apply",
                "--whitespace=nowarn",
                str(task_dir / "solution" / "solution.patch")],
            cwd=repo,
            check=True,
            capture_output=True,
        )

    return repo


def local_check(task_dir: Path, base_repo: Path) -> dict:
    task_dir = Path(task_dir)
    f2p = json.loads(
        (task_dir / "tests" / "fail_to_pass.json").read_text()
    )
    files = sorted({t.split("::")[0] for t in f2p})
    g = _grade()

    out = {
        "task": task_dir.name,
        "runner": "pytest"
        if have_pytest()
        else "mini_pytest (no pytest in this env)"
    }

    for label, patched in (("nop", False), ("oracle", True)):
        repo = prepare_repo(base_repo, task_dir, patched)
        res = run_tests(repo, files)

        # Feature tests only. The regression suite (pass_to_pass) is covered by the Harbor oracle run.
        v = g.compute(res, f2p, [])
        out[label] = {
            "reward": v["reward"],
            "f2p_passed": v["f2p_passed"],
            "f2p_total": v["f2p_total"],
            "regressions": v["regressions"],
        }

        shutil.rmtree(repo.parent, ignore_errors=True)

    out["ok"] = (
        out["nop"]["reward"] == 0.0
        and out["oracle"]["reward"] == 1.0
    )
    return out


def harbor_run(
    task_dir: Path,
    agent: str,
    out_dir: Path,
    timeout: int = 3600,
) -> dict:
    """Official check: harbor run -p <task_dir> -a <nop|oracle> -k 1 -o <out_dir> --no-delete -y"""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "harbor",
        "run",
        "-p",
        str(task_dir),
        "-a",
        agent,
        "-k",
        "1",
        "-o",
        str(out_dir),
        "--no-delete",
        "-y",
    ]

    r = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    (out_dir / f"{agent}.log").write_text(
        r.stdout + "\n" + r.stderr
    )

    reward = None
    for p in sorted(out_dir.rglob("reward.txt")):
        try:
            reward = float(p.read_text().strip())
        except ValueError:
            pass

    expected = 0.0 if agent == "nop" else 1.0

    return {
        "agent": agent,
        "returncode": r.returncode,
        "reward": reward,
        "expected": expected,
        "ok": reward == expected,
    }
