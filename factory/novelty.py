"""Novelty gate: a candidate is rejected if the identifiers it would introduce already exist upstream."""
from __future__ import annotations
import re
from pathlib import Path
from .scan import identifiers
from .spec import Spec


def check(spec: Spec, repo: Path) -> dict:
    repo = Path(repo)
    known = identifiers(repo / "src")
    hits = [s for s in spec.new_symbols if s in known]
    changeLog = (repo / "CHANGES.md").read_text() if (repo / "CHANGES.md").exists() else ""
    warn = [s for s in spec.new_symbols if re.search(rf"\b{re.escape(s)}\b", changeLog)]
    return {"id": spec.id, "novel": not hits, "existing_symbols": hits, "changelog_mentions": warn,
            "reason": f"already defined upstream: {hits}" if hits else ""}
