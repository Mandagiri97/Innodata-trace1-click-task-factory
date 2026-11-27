#!/usr/bin/env python3
"""Reward computation (stdlib only; runs inside the task container and in the factory).

reward = 0.0 if any pass_to_pass test failed (or a module failed to import);
         else (# fail_to_pass passed) / (# fail_to_pass)  -> 1.0 when all pass.
"""
import argparse, json, sys, xml.etree.ElementTree as ET
from pathlib import Path


def parse_junit(junit: Path, root: Path) -> dict:
    """Return {node_id: 'passed'|'failed'|'skipped'}; collection errors map to '__collection_error__*'."""
    out = {}
    for case in ET.parse(junit).getroot().iter("testcase"):
        cls, name = case.get("classname", ""), case.get("name", "")
        if not cls:  # collection/import error: pytest emits an empty classname
            out[f"__collection_error__{name}"] = "failed"
            continue
        parts = cls.split(".")
        node = None
        for i in range(len(parts), 0, -1):
            rel = "/".join(parts[:i]) + ".py"
            if (Path(root) / rel).exists():
                node = rel + "".join("::" + p for p in parts[i:]) + "::" + name
                break
        node = node or cls.replace(".", "/") + ".py::" + name
        if case.find("failure") is not None or case.find("error") is not None:
            out[node] = "failed"
        elif case.find("skipped") is not None:
            out[node] = "skipped"
        else:
            out[node] = "passed"
    return out


def compute(results: dict, f2p: list, p2p: list) -> dict:
    p2p_set = set(p2p)
    broken = sorted(k for k, v in results.items() if v == "failed"
                    and (k.startswith("__collection_error__") or k in p2p_set or k.split("[")[0] in p2p_set))
    passed = [t for t in f2p if results.get(t) == "passed"]
    reward = 0.0 if broken else (len(passed) / len(f2p) if f2p else 0.0)
    return {"reward": reward, "f2p_total": len(f2p), "f2p_passed": len(passed),
            "f2p_failed": [t for t in f2p if t not in passed], "regressions": broken}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--junit", required=True); ap.add_argument("--f2p", required=True)
    ap.add_argument("--p2p", required=True); ap.add_argument("--root", default="/app")
    ap.add_argument("--out", default="/logs/verifier")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    try:
        res = parse_junit(Path(a.junit), Path(a.root))
        verdict = compute(res, json.loads(Path(a.f2p).read_text()), json.loads(Path(a.p2p).read_text()))
    except Exception as exc:  # unreadable junit = tests did not run = reward 0.0 (not a crash)
        verdict = {"reward": 0.0, "error": repr(exc)}
    (out / "grade.json").write_text(json.dumps(verdict, indent=1))
    (out / "reward.txt").write_text(f"{verdict['reward']}\n")
    print(json.dumps(verdict)[:2000])
    return 0


if __name__ == "__main__":
    sys.exit(main())

