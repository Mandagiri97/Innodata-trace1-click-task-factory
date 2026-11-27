"""Propose stage: ask the LLM for candidate feature specs (or load the curated seed specs)."""
from __future__ import annotations
import json
from pathlib import Path
from . import config, llm
from .spec import Spec, load

SYSTEM = """You design feature-development tasks for benchmarking AI coding agents on the Python library Click.
Return JSON: {"specs": [ ... ]}. Each spec has exactly these keys:
id (snake_case), title, category (behaviour category, e.g. type-conversion, parameter-rules, command-routing,
output-formatting, help-rendering, shell-completion, testing-utils),
summary, user_story, new_symbols (identifiers the feature introduces), module (Click module touched), difficulty (1-5),
behaviours (precise, testable rules), errors (exact messages and exception types), edge_cases.
Rules: NEW features or changed behaviour only (never bug fixes); deterministic; no network, time or randomness;
testable through click.testing.CliRunner; must not duplicate anything Click already offers (see the symbol list);
the public API and every error message must be fully specified so independent solutions pass the same tests;
tasks must differ from each other in behaviour, rules or interactions (not just names)."""


def propose(scan: dict, n: int = 12) -> list[Spec]:
    user = json.dumps({"how_many": n, "click_modules": scan["modules"]})[:60000]
    data = json.loads(llm.complete(SYSTEM, user, temperature=0.7))
    specs = []
    for raw in data.get("specs", []):
        try:
            specs.append(Spec.from_dict(raw))
        except (ValueError, TypeError) as e:
            print(f"[propose] dropped invalid spec {raw.get('id')}: {e}")
    return specs


def load_seed_specs() -> list[Spec]:
    return [load(p) for p in sorted(config.SEED_DIR.glob("*/spec.json"))]

