"""Diversity gate: choose k substantively different specs; write the pairwise matrix."""
from __future__ import annotations
import itertools, re
from .spec import Spec

STOP = set("the a an and or of to in is are be for with as on by it that this from at not no if when then".split())


def tokens(spec: Spec) -> set[str]:
    return {w for w in re.findall(r"[a-z_]{3,}", spec.text().lower()) if w not in STOP}


def similarity(a: Spec, b: Spec) -> float:
    ta, tb = tokens(a), tokens(b)
    jac = len(ta & tb) / max(1, len(ta | tb))
    # same primary module AND same behaviour category = same kind of change, however it is worded
    return 1.0 if (a.module == b.module and a.category == b.category) else jac


def select(specs: list[Spec], k: int, threshold: float = 0.35) -> tuple[list[Spec], dict]:
    matrix = {f"{a.id}|{b.id}": round(similarity(a, b), 3) for a, b in itertools.combinations(specs, 2)}
    chosen: list[Spec] = []
    for s in sorted(specs, key=lambda s: (-s.difficulty, s.id)):
        if all(similarity(s, c) < threshold for c in chosen):
            chosen.append(s)
        if len(chosen) == k:
            break
    return chosen, {"threshold": threshold, "pairwise": matrix, "selected": [s.id for s in chosen],
                    "rejected": [s.id for s in specs if s not in chosen]}
