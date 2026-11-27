"""Package stage: render a Harbor 0.25.x task directory from a spec + patch + feature tests."""
from __future__ import annotations
import ast, json, shutil
from pathlib import Path
from . import config
from .spec import Spec

TPL = Path(__file__).parent / "templates"


def dockerfile_text() -> str:
    return (TPL / "Dockerfile.tmpl").read_text().replace("__IMAGE__", config.PYTHON_IMAGE) \
        .replace("__REPO_URL__", config.REPO_URL).replace("__BASE_COMMIT__", config.BASE_COMMIT)


def render_instruction(s: Spec) -> str:
    """Agent-visible requirements. Describes behaviour and exact messages; never mentions tests."""
    lines = [f"# {s.title}", "",
             "The repository at `/app` is [Click](https://github.com/pallets/click), a Python toolkit for "
             "building command-line interfaces (source in `src/click/`). Implement the feature below. "
             "All existing behaviour must keep working. No network access is needed or available to the feature.", "",
             "## Summary", "", s.summary, "", "## Public API", ""]
    lines += [f"- {a}" for a in s.api]
    lines += ["", "## Required behaviour", ""]
    lines += [f"{i}. {b}" for i, b in enumerate(s.behaviours, 1)]
    if s.errors:
        lines += ["", "## Errors", ""] + [f"- {e}" for e in s.errors]
    if s.edge_cases:
        lines += ["", "## Edge cases", ""] + [f"- {e}" for e in s.edge_cases]
    lines += ["", "## Notes", "",
              "- Make new public names importable exactly as written in the Public API section.",
              "- Messages must match the text above exactly (including quotes and punctuation).", ""]
    return "\n".join(lines)


def task_toml(s: Spec) -> str:
    q = json.dumps  # JSON string escaping is valid TOML basic-string escaping
    return "\n".join([
        'schema_version = "1.4"', "",
        "[metadata]",
        f"repo = {q(config.REPO_SLUG)}, "f"repo_url = {q(config.REPO_URL.removesuffix('.git'))}",
        f"base_commit = {q(config.BASE_COMMIT)}, "f"license = {q(config.LICENSE)}",
        'language = "python"', 'test_runner = "pytest"', 'task_type = "feature"',
        f"task_id = {q(s.id)}, "f"title = {q(s.title)}, "f"category = {q(s.category)}",
        f"module = {q(s.module)}, "f"difficulty = {s.difficulty}", "",
        "[verifier]", "timeout_sec = 900.0", "",
        "[agent]", "timeout_sec = 1800.0", "",
        "[environment]", "build_timeout_sec = 900.0", ""])


def feature_test_ids(test_files: list[Path]) -> list[str]:
    ids = []
    for f in sorted(test_files):
        for n in ast.parse(f.read_text()).body:
            if isinstance(n, ast.FunctionDef) and n.name.startswith("test"):
                ids.append(f"tests/{f.name}::{n.name}")
    return ids


def build_task(spec: Spec, patch: Path, test_files: list[Path], p2p_ids: list[str], out_root: Path) -> Path:
    d = Path(out_root) / spec.id
    shutil.rmtree(d, ignore_errors=True)

    (d / "environment").mkdir(parents=True, exist_ok=True)
    (d / "solution").mkdir(exist_ok=True)
    (d / "tests").mkdir(exist_ok=True)

    (d / "instruction.md").write_text(render_instruction(spec))
    (d / "task.toml").write_text(task_toml(spec))
    (d / "environment" / "Dockerfile").write_text(dockerfile_text())
    shutil.copy(patch, d / "solution" / "solution.patch")
    shutil.copy(TPL / "solve.sh", d / "solution" / "solve.sh")

    for f in test_files:
        shutil.copy(f, d / "tests" / f.name)

    shutil.copy(TPL / "test.sh", d / "tests" / "test.sh")
    shutil.copy(TPL / "grade.py", d / "tests" / "grade.py")

    f2p = feature_test_ids(test_files)
    (d / "tests" / "fail_to_pass.json").write_text(json.dumps(f2p, indent=1))
    (d / "tests" / "pass_to_pass.json").write_text(json.dumps(sorted(p2p_ids), indent=0))

    for sh in (d / "solution" / "solve.sh", d / "tests" / "test.sh"):
        sh.chmod(0o755)

    return d
