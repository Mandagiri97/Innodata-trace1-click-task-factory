"""Report stage: build summary.md from the evidence JSON files."""
from __future__ import annotations
import json
from pathlib import Path
from . import config


def _load(name, default):
    p = config.RESULTS_DIR / name
    return json.loads(p.read_text()) if p.exists() else default


def write() -> Path:
    p = config.RESULTS_DIR
    novelty, div = _load("novelty.json", []), _load("diversity.json", {})
    tools, mut = _load("tool_validation.json", []), {r["task"]: r for r in _load("mutation.json", [])}
    harbor = _load("harbor_validation.json", {})
    rows = ["| task | diversity | tool map | tool oracle | harbor map | harbor oracle | mutants | kill rate |",
            "|---|---|---|---|---|---|---|---|"]
    for r in tools:
        task, n, h = r["task"], mut.get(r["task"], {}), harbor.get(r["task"], {})
        rows.append(f"| {task} | {n.get('diversity', '-')} | {r['map']['reward']} | {r['oracle']['reward']} | "
                    f"{h.get('map', {}).get('reward', 'not run')} | {h.get('oracle', {}).get('reward', 'not run')} | "
                    f"{n.get('mutants', '-')} | {n.get('kill_rate', '-')} |")
    lines = ["# Run summary", "", f"- Repo: `{config.REPO_SLUG}` @ `{config.BASE_COMMIT}`",
             f"- Tasks packaged: {len(tools)}", "", "## Validation per task", "", *rows, "",
             "## Novelty gate", "", *(
                 f"- `{n['id']}`: {'novel' if n['novel'] else 'REJECTED'} â€” {n['reason']}"
                 for n in novelty), "",
             "## Diversity gate", "",
             f"- Selected: {div.get('selected')}", f"- Rejected: {div.get('rejected')}",
             f"- Threshold: {div.get('threshold')}", ""]
    surv = [r["task"] for r in mut.values() if r.get("survivors", [])]
    if surv:
        lines += ["## Surviving mutants (tests did not reduce)", ""] + [
            f"- `{t}`: {', '.join(s['operator'] for s in mut[t]['survivors'])}"
            for t in surv] + [""]
    out = p / "summary.md"
    out.write_text("\n".join(lines))
    return out

