# Run summary

- Repo: `pallets/click` @ `08b803cf32ceb2ae6a772c62d5da42757a897d44`
- Tasks packaged: 5

## Validation per task

| task | difficulty | local nop | local oracle | harbor nop | harbor oracle | mutants | kill rate |
|---|---:|---:|---:|---|---|---:|---:|
| conflicts_with | 3 | 0.0 | 1.0 | not run | not run | 16 | 1.0 |
| group_aliases | 3 | 0.0 | 1.0 | not run | not run | 19 | 1.0 |
| byte_size | 2 | 0.0 | 1.0 | not run | not run | 46 | 0.957 |
| format_table | 2 | 0.0 | 1.0 | not run | not run | 43 | 0.977 |
| help_examples | 2 | 0.0 | 1.0 | not run | not run | 8 | 1.0 |

## Novelty gate

- `byte_size`: novel
- `conflicts_with`: novel
- `format_table`: novel
- `group_aliases`: novel
- `help_examples`: novel

## Diversity gate

- selected: `['conflicts_with', 'group_aliases', 'byte_size', 'format_table', 'help_examples']`
- rejected: `[]`
- threshold: `0.35`

## Surviving mutants (tests did not notice)

- `byte_size`: `src/click/types.py:937` (constant)
- `byte_size`: `src/click/types.py:937` (return-none)
- `format_table`: `src/click/termui.py:412` (constant)
