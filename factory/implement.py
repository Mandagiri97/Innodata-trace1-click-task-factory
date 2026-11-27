"""Implement stage: LLM writes the feature (as exact-match edits) and plain-function tests in a scratch copy
of the repo at the base commit; the patch is git diff of src/ only."""
from __future__ import annotations
import json, shutil, subprocess
from pathlib import Path
from . import config, llm
from .spec import Spec

SYSTEM = """You are a senior Python engineer extending the Click library. Implement the feature spec EXACTLY.
Return JSON: {"edits": [{"path": "src/click/x.py", "old": "<exact existing text, appears once>", "new": "<replacement>"}],
"tests": "<complete content of one pytest file>"}.
Edits: old must match the current file text exactly once (include enough context). Do not touch tests/ in edits.
Tests: plain def test_*() functions only (NO fixtures, NO parametrize, NO classes); create CliRunner inline;
use import pytest only for pytest.raises; each test asserts one behaviour of the spec, including every exact
error message; tests must fail on the original code and pass on yours; no network, time or randomness."""


def apply_edits(root: Path, edits: list[dict]) -> None:
    for e in edits:
        p = Path(root) / e["path"]
        if e.get("create") is not None:
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(e["create"]); continue
        s = p.read_text()
        if s.count(e["old"]) != 1:
            raise ValueError(f"edit for {e['path']}: 'old' matched {s.count(e['old'])} times (need exactly 1): {e['old'][:70]!r}")
        p.write_text(s.replace(e["old"], e["new"]))


def _context(repo: Path, spec: Spec, limit: int = 70000) -> str:
    f = Path(repo) / "src" / "click" / f"{spec.module}.py"
    text = f.read_text()
    return text if len(text) <= limit else text[:limit]  # large modules are truncated; edits must anchor inside


def make_patch(repo: Path, spec: Spec, edits: list[dict], tests: str, workdir: Path) -> tuple[Path, Path]:
    wt = Path(workdir) / f"wt_{spec.id}"
    shutil.rmtree(wt, ignore_errors=True)
    shutil.copytree(repo, wt, ignore=shutil.ignore_patterns("_pycache_", ".venv"))
    if not (wt / ".git").exists():
        subprocess.run("git init -q && git add -A && git -c user.email=f@f -c user.name=f commit -qm base",
                       shell=True, cwd=wt, check=True, capture_output=True)
    apply_edits(wt, edits)
    diff = subprocess.run(["git", "diff", "--", "src"], cwd=wt, capture_output=True, text=True, check=True).stdout
    if not diff.strip():
        raise ValueError("empty patch")
    out = Path(workdir) / "generated" / spec.id
    out.mkdir(parents=True, exist_ok=True)
    patch = out / "solution.patch"; patch.write_text(diff)
    test = out / f"test_feature_{spec.id}.py"; test.write_text(tests)
    return patch, test


def implement(repo: Path, spec: Spec, workdir: Path, feedback: str = "", prior: dict | None = None) -> tuple[Path, Path, dict]:
    user = json.dumps({"spec": spec.model_dump(), "module_source": _context(repo, spec),
                       "previous_attempt": prior, "failure_feedback": feedback[-4000:]})
    data = json.loads(llm.complete(SYSTEM, user, temperature=0.2))
    patch, test = make_patch(repo, spec, data["edits"], data["tests"], workdir)
    return patch, test, data
