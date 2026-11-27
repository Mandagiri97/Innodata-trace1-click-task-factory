# Mutation testing history (seed tasks, mini-runner, 60-mutant cap)

| task | first run killed / total | after strengthening tests |
|---|---:|---:|
| conflicts_with | 16 / 22 (0.727) | 16 / 16 (1.000) |
| group_aliases | 18 / 19 (0.947) | 19 / 19 (1.000) |
| byte_size | 39 / 46 (0.848) | 44 / 46 (0.957) |
| format_table | 39 / 43 (0.907) | 42 / 43 (0.977) |
| help_examples | 8 / 8 (1.000) | 8 / 8 (1.000) |

Remaining survivors (see `mutation.json`, `summary.md`):

- `byte_size`: `__repr__` returns `"BYTE_SIZE"` (2 mutants). Not specified by the task, so deliberately untested.
- `format_table`: `zip(..., strict=True)` -> `strict=False` is equivalent because lengths are always equal.
