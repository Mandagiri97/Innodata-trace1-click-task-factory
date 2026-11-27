"""Repair stage: feed validation failures back to the implementer (bounded retries)."""
from __future__ import annotations
from pathlib import Path
from .implement import implement
from .package import build_task
from .validate import local_check


def implement_with_repair(repo, spec, workdir, tasks_root, p2p_ids, max_attempts: int = 3):
    feedback, prior, log = "", None, []
    for attempt in range(1, max_attempts + 1):
        try:
            patch, test, prior = implement(repo, spec, workdir, feedback, prior)
            task = task = build_task(spec, patch,[test], p2p_ids,tasks_root / f"attempt{attempt}")
            res = local_check(task, repo)
        except Exception as exc:  # bad edit anchors, invalid JSON, apply errors ...
            feedback = f"attempt {attempt} crashed: {exc!r}"
            log.append({"attempt": attempt, "error": repr(exc)})
            continue
        log.append({"attempt": attempt, "check": res})
        if res["ok"]:
            return task, log
        feedback = f"attempt {attempt}: nop={res['nop']} oracle={res['oracle']}"
    return None, log

