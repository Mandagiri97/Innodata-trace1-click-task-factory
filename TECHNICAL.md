# Technical explanation

## Design decisions
- **One reward rule, one place.** `factory/templates/grade.py` (stdlib only) turns a pytest JUnit file into the reward:
  any `pass_to_pass` failure or collection error gives 0.0; otherwise the share of `fail_to_pass` tests that pass.
  The same file runs in the container (via `tests/test.sh`) and in the factory's local check.
- **Task shape.** `environment/Dockerfile` clones click and checks out the recorded hash (it asserts `git rev-parse HEAD`
  equals it). `solution/solve.sh` applies `solution.patch` to `/app`. `tests/test.sh` copies `test_feature_*.py` into
  `/app/tests`, runs the full suite, and always writes `/logs/verifier/reward.txt` (a missing reward would be an environment crash).
- **Feature tests are plain functions** (no fixtures or parametrize), so node IDs are exact and stable.
  `instruction.md` is rendered from the spec; it never mentions tests.
- **Gates before cost.** novelty and diversity run before any model call for implementation; the Docker-free local check
  (nop must give 0.0, oracle 1.0) runs before the slow Harbor run; mutation testing measures whether tests would notice broken code.
- **Mutation testing** mutates only lines added by the reference patch (comparison flips, and/or swaps, negated ifs,
  dropped returns/raises/calls, arithmetic swaps, constant and message changes). It found real weaknesses on the first run (see `results/mutation_history.md`).
- **Repair loop** feeds failure feedback to the implementer, max 3 attempts, then the candidate is rejected with its log in `results/rejected.json`.
- **LLM edits are exact-match search/replace blocks**, applied only if the anchor text occurs exactly once; this avoids fragile diffs.

## Task variation strategy
Specs are compared on primary module + behaviour category (same pair = same kind of change, rejected) and on lexical overlap of
behaviours/API (threshold 0.35). The shipped five differ in kind: parameter-type conversion, option interaction rules,
group command routing, a pure formatting utility, and help-page rendering. The pairwise matrix is in `results/diversity.json`.

## Assumptions
- Base commit is the head of click `main` as supplied in `click-main.zip`; its CI was green. This is not a release tag; set
  `FACTORY_BASE_COMMIT` to use one (the pipeline asserts the hash in Docker and in `repo.ensure_clone`).
- Docker has network access at image build time (git clone, pip). Tests themselves use no network.
- `pass_to_pass` function-level IDs match parametrized variants (`id[...]`). A test that already fails at baseline in Docker would make oracle score 0.0; `python cli.py baseline` detects this and fails loudly.

## Reused components
Harbor 0.25.x task layout and CLI, Click's own test suite and `CLIRunner`, pytest JUnit output, stdlib `ast`/`difflib`-free logic, `git apply`.

## Models and tools (declare in submission)
- Pipeline LLM stages: OpenAI chat model named by `OPENAI_MODEL` (event-provided key), temperature 0.2 for implementation and 0.7 for proposals, seed fixed, responses cached on disk.
- The 5 seed tasks and this code base were written with Claude (Anthropic) in a chat sandbox; no other tools generated task content.
- Tools: Python 3.12, Docker, Harbor 0.25.x, git, pytest.

## Known limitations
Not yet exercised in this snapshot: real Docker/Harbor runs, the real OpenAI stages, and the full regression suite (see README status table).
Flake detection is opt-in: `--harbor --flake-runs 3` repeats the oracle run (default is a single run); the feature tests are deterministic by construction.