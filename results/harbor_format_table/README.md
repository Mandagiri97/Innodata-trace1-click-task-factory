# Harbor verification: format_table

Verified on 2026-11-28 using the restored `pass_to_pass.json` list from the full Click suite (620 IDs, including 23 pager tests) and a task image with `less` installed.

| Run | Reward | Feature tests | Regressions |
| --- | ---: | ---: | ---: |
| ftv1 | 1.0 | 11/11 | 0 |
| ftv2 | 1.0 | 11/11 | 0 |
| ftv3 | 1.0 | 11/11 | 0 |
| ft_nop | 0.0 (expected) | 0/11 | 0 |

The three oracle runs validate the task solution. The nop run confirms the task tests reject an empty solution. Raw `grade.json` files are in the sibling run folders.

Only `format_table` is Harbor-verified here. Other tasks were checked locally and are not claimed as Harbor-verified.
