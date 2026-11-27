# Manual fixes and provenance (honest log)

Provenance of the 5 shipped tasks. They are seed tasks: the specs, reference patches and feature tests were written by the AI assistant Claude (Anthropic) while building this repository in an offline sandbox (no OpenAI key, no Docker, no Harbor). They were then pushed through the same automated gates the LLM pipeline uses (novelty → diversity → package → nop/oracle check → mutation testing). The OpenAI stages (`propose`, `implement`, `repair`) are implemented and covered by an offline fake-LLM test, but have not been run against a real model in this repository snapshot. Run `python cli.py run --all` to regenerate tasks with them.

## Manual changes made to the seed tasks after the first mutation-testing run

| # | Task | Problem found | Fix |
|---:|---|---|---|
| 1 | `conflicts_with` | `TypeError` test also passed on the unmodified repo (Python itself raises `TypeError` for an unknown kwarg) | Test now matches the exact message with an anchored regex |
| 2 | `byte_size` | Mutation run: `TB` unit never exercised; error-message check used substring match | Added cases for every unit; compare the full error string |
| 3 | `conflicts_with`, `group_aliases`, `format_table` | Message checks used substring / unanchored regex, so a changed message survived | Anchored regexes / full-line equality |
| 4 | `conflicts_with` | Dead fallback branch in the reference patch (survived 6 mutants) | Removed the dead branch |
| 5 | `conflicts_with` | Instruction wording “first declared name” was ambiguous | Reworded to “first option string” |

See `mutation_history.md` for the before/after numbers.
