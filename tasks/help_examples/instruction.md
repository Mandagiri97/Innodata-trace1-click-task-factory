# Add an examples section to command help

The repository at `/app` is [Click](...), a Python toolkit for building command-line interfaces (source in `src/click/`). Implement the feature below. All existing behaviour must keep working. No network access is needed or available to the feature.

## Summary

Let commands document usage examples that are rendered in a dedicated section of the help page.

## Public API

- `click.Command(..., examples=None)` (also accepted by `click.command(...)`, `click.group(...)` and `click.Group`): a sequence of strings. Stored as `Command.examples`, a `list[str]`, `[]` by default.
- `Command.format_examples(ctx, formatter)`: writes the section; `format_help` calls it.

## Required behaviour

1. When `examples` is non-empty, the help page has a section headed `Examples:` with each example on its own line, indented by two spaces, in the given order.
2. The section comes after the options (and, for groups, after the Commands section) and before the epilog.
3. Examples are never re-wrapped: a long example stays on one line.
4. The literal text `{prog}` inside an example is replaced by the command path of the command being shown (e.g. `tool sub`). Other braces are untouched.
5. No examples means no section and no extra blank lines. Any sequence (list, tuple) is accepted.
6. `Command.to_info_dict` is unchanged (it has no `examples` key).

## Edge cases

- For subcommand `sub` of a program invoked as `tool`, the example `{prog} --flag` is shown as `tool sub --flag`.

## Notes

- Make new public names importable exactly as written in the Public API section.
- Messages must match the text above exactly (including quotes and punctuation).