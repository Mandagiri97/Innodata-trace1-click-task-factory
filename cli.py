#!/usr/bin/env python3
"""Click-task-factory CLI. See README.md.

    python cli.py seed --repo <click checkout>    # no LLM: package + validate + mutate the curated seed specs
    python cli.py run --all                       # full LLM pipeline (needs OPENAI_API_KEY, OPENAI_MODEL, Docker)
"""

from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from factory import config, diversity, mutate, novelty, package, report, repo as repo_mod, scan, validate
from factory.spec import Spec


def dump(name: str, data) -> None:
    config.RESULTS_DIR.mkdir(exist_ok=True)
    (config.RESULTS_DIR / name).write_text(json.dumps(data, indent=1, default=str))


def get_repo(a) -> Path:
    return Path(a.repo) if a.repo else repo_mod.ensure_clone()


def p2p_for(repo: Path) -> list[str]:
    base = config.RESULTS_DIR / "baseline.json"
    if base.exists():  # real IDs that pass in Docker at the base commit
        return json.loads(base.read_text())["passed_ids"]
    return repo_mod.collect_static_ids(repo / "tests")


def finish(repo: Path, tasks: list[Path], a) -> None:
    local = [validate.local_check(t, repo) for t in tasks]
    for r in local:
        spec_file = config.SEED_DIR/r["task"] / "spec.json"
        r["difficulty"] = Spec.from_dict(json.loads(spec_file.read_text())).difficulty if spec_file.exists() else ""
    dump("local_validation.json", local)
    if not a.skip_mutation:
        dump("mutation.json", [mutate.run(t, repo) for t in tasks])
    if a.harbor:
        h = {}
        for t in tasks:
            h[t.name] = {
                ag: validate.harbor_run(t, ag, config.RESULTS_DIR / "harbor" / t.name / ag)
                for ag in ("nop", "oracle")
            }
            if a.flake_runs:
                reruns = [
                    validate.harbor_run(t, "oracle", config.RESULTS_DIR / "harbor" / t.name / f"oracle_rerun{i}")
                    for i in range(1, a.flake_runs + 1)
                ]
                h[t.name]["flaky"] = any(not r["ok"] for r in reruns)
                h[t.name]["oracle_reruns"] = [r["reward"] for r in reruns]
        dump("harbor_validation.json", h)
        print(f"summary -> {report.write()}")


def cmd_seed(a) -> None:
    from factory.compose import load_seed_specs
    repo = get_repo(a)
    specs = load_seed_specs()
    nov = [novelty.check(s, repo) for s in specs]; dump("novelty.json", nov)
    ok = [s for s, n in zip(specs, nov) if not n["novel"]]
    chosen, matrix = diversity.select(ok, config.N_TASKS); dump("diversity.json", matrix)
    p2p = p2p_for(repo)
    tasks = [package.build_task(s, config.SEED_DIR / s.id / "solution.patch",
                                list((config.SEED_DIR / s.id / "tests").glob("test_feature_*.py")), p2p, config.TASKS_DIR)
             for s in chosen]
    finish(repo, tasks, a)


def cmd_run(a) -> None:
    from factory.propose import propose
    from factory.repair import implement_with_repair
    repo = get_repo(a)
    sc = scan.scan(repo)
    if not a.skip_baseline:
        repo_mod.baseline_in_docker(repo)
    specs = propose(sc, a.candidates); dump("candidates.json", [s.model_dump() for s in specs])
    nov = [novelty.check(s, repo) for s in specs]; dump("novelty.json", nov)
    ok = [s for s, n in zip(specs, nov) if not n["novel"]]
    ranked, matrix = diversity.select(ok, len(ok)); dump("diversity.json", matrix)
    p2p, tasks, rejected = p2p_for(repo), [], {}
    for s in ranked:
        if len(tasks) == config.N_TASKS:
            break
        t, log = implement_with_repair(repo, s, config.WORKDIR, config.TASKS_DIR, p2p)
        tasks.append(t) if t else rejected.__setitem__(s.id, log)
    dump("rejected.json", rejected)
    finish(repo, tasks, a)


def main() -> int:
    config.load_env()
    ap = argparse.ArgumentParser(prog="cli.py")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--repo", help="local click checkout at the base commit (default: clone into work/)")
        p.add_argument("--harbor", action="store_true", help="also run the official harbor nop/oracle checks")
        p.add_argument("--skip-mutation", action="store_true")
        p.add_argument("--flake-runs", type=int, default=0, help="extra oracle reruns per task (needs --harbor)")

    s = sub.add_parser("seed"); common(s); s.set_defaults(fn=cmd_seed)
    r = sub.add_parser("run"); common(r); r.add_argument("--all", action="store_true")
    r.add_argument("--skip-baseline", action="store_true")
    r.add_argument("--candidates", type=int, default=12)
    r.set_defaults(fn=cmd_run)
    b = sub.add_parser("baseline");b.add_argument("--repo", help="local click checkout")
    b.set_defaults(fn=lambda a: repo_mod.baseline_in_docker(get_repo(a)))
    sub.add_parser("report").set_defaults(fn=lambda a: print(report.write()))
    a = ap.parse_args()
    a.fn(a)
    return 0

if __name__ == "__main__":
    sys.exit(main())
