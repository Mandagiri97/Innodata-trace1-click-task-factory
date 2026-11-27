# click-task-factory

A task factory for generating and validating Click feature tasks. This repository contains five packaged tasks, with local feature-test coverage and recorded Harbor verification for `format_table`.

Innodata AI Hackathon, Track 1. Reads `pallets/click` at one fixed commit and produces 5 distinct feature-development task packages in Harbor 0.25.x format (`instruction.md`, `solution/`, `tests/`, `environment/Dockerfile`, `task.toml`).

Base commit (`base_commit` in every `task.toml`): `08b803cf32ceb2ae6a772c62d5da42757a897d44` (pallets/click `main`, "Python 3.11 cleanups (#3921)").

## Status

The five task packages and their seed patches and feature tests are present in this repository. Feature tests for all five tasks passed locally. Harbor verification is recorded for `format_table`: three Oracle runs each passed all 11 feature tests with reward `1.0` and no regressions. A `nop` run correctly rejected the empty solution with reward `0.0`. The grade files and run summary are in [`results/harbor_format_table/`](results/harbor_format_table/). The other four tasks are locally verified only and are not claimed as Harbor-verified.

## Quickstart (macOS/Linux, Docker running, Python 3.11+)

```
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt           # installs harbor==0.25.*, pytest, openai
git clone https://github.com/pallets/click.git work/click
git -C work/click checkout 08b803cf32ceb2ae6a772c62d5da42757a897d44
pytest -q tests/test_factory.py           # set CLICK_BASE_REPO=work/click first

python cli.py baseline --repo work/click  # builds the image, runs the full suite, writes real pass_to_pass IDs
python cli.py seed --repo work/click --harbor   # package -> local check -> harbor nop + oracle -> mutation -> summary
cat results/summary.md

# LLM mode: needs OPENAI_API_KEY + OPENAI_MODEL in .env
python cli.py run --all --repo work/click --harbor
```

Official checks for one task:

```
harbor run -p tasks/byte_size -a nop    -k 1 -o out/nop    --no-delete -y   # expect reward 0.0
harbor run -p tasks/byte_size -a oracle -k 1 -o out/oracle --no-delete -y   # expect reward 1.0
```

If oracle gives 0.0, open the trial's `verifier/grade.json` (lists `regressions` and `f2p_failed`) and `verifier/pytest.log`.

## Pipeline

```mermaid
flowchart LR
  A[repo: clone @ base_commit] --> B[scan: AST map + identifiers]
  B --> C[propose: LLM candidate specs]
  C --> D[novelty gate]
  D --> E[diversity gate]
  E --> F[implement: LLM edits + tests in scratch copy]
  F --> G[package: Harbor task dir]
  G --> H{local check: nop 0.0 / oracle 1.0}
  H -- fail --> R[repair: failure log back to LLM, max 3]
  R --> F
  H -- pass --> I[harbor nop + oracle in Docker]
  I --> J[mutation testing]
  J --> K[report: results/summary.md]
```

## The 5 tasks

| id | behaviour category | module | difficulty |
|---|---|---|---|
| byte_size | type conversion | types | 2 |
| conflicts_with | parameter rules | core | 3 |
| group_aliases | command routing | core | 3 |
| format_table | output formatting | termui | 2 |
| help_examples | help rendering | core | 2 |

## Layout

```
cli.py              seed | run | baseline | report
factory/            repo scan propose novelty diversity implement repair package validate mutate report llm
factory/templates/  Dockerfile.tmpl, test.sh, solve.sh, grade.py (reward rule)
seed/<id>/          spec.json, solution.patch, tests/test_feature_<id>.py  (curated seed tasks)
tasks/<id>/         the packaged Harbor tasks (output)
results/            evidence: novelty, diversity, local_validation, mutation, summary, manual_fixes
tools/mini_pytest.py  stand-in test runner for machines without pytest (not used in Docker)
tests/test_factory.py unit tests of the factory itself
```

More detail (design decisions, assumptions, models and tools): `TECHNICAL.md`.
