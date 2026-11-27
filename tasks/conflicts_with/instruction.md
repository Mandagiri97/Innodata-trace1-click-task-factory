# Add conflicts_with to Option for mutually exclusive options

The repository at `/app` is [Click](...), a Python toolkit for building command-line interfaces (source in `src/click/`). Implement the feature below. All existing behaviour must keep working. No network access is needed or available to the feature.

## Summary

Let an option declare other parameters that must not be supplied together with it, so tools can express mutually exclusive flags without hand-written checks.

## Public API

- `click.Option(..., conflicts_with=None)` and `@click.option(..., conflicts_with=[...])`: a sequence of parameter names (the Python names the callback receives, e.g. `"fmt"` for `--format ...`).
- `Option.conflicts_with` is a `tuple[str, ...]` of those names, `()` by default.

## Required behaviour

1. If the declaring option and any named parameter are both given on the command line, parsing fails with a usage error (exit code 2, normal `Usage:` / `Try ... --help` lines) whose last message line is `Error: Option '<A>' cannot be used together with '<B>'.`
2. `<A>` is the first option string (the first declaration starting with `-`) of the declaring option, e.g. `--json` for `click.option("--json", "as_json", ...)`. `<B>` is the first option string of the conflicting option, which is looked up by parameter name among the command's parameters.
3. If several named parameters were supplied, `<B>` is the first one in `conflicts_with` order. The result does not depend on the order of arguments on the command line.
4. Only values given on the command line count. A value coming from an environment variable or a default never causes a conflict.
5. Either side may declare the conflict, or both. When both declare it, one usage error is raised (which option is named depends on processing order).
6. Names that do not match any supplied parameter, or do not exist, are ignored.
7. Everything else about parsing and existing options is unchanged.

## Errors

- Passing a plain `str` as `conflicts_with` raises `TypeError("'conflicts_with' must be a sequence of parameter names.")` when the option is constructed.

## Edge cases

- `--csv --json` and `--json --csv` produce the same error.
- With `conflicts_with=["csv", "yaml"]` and `--yaml --csv --json`, the message names `--csv`.

## Notes

- Make new public names importable exactly as written in the Public API section.
- Messages must match the text above exactly (including quotes and punctuation).