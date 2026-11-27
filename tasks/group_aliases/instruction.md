# Add command aliases to Group

The repository at `/app` is [Click](...), a Python toolkit for building command-line interfaces (source in `src/click/`). Implement the feature below. All existing behaviour must keep working. No network access is needed or available to the feature.

## Summary

Allow a subcommand to be reachable under alternative names, for example `tool ls` for `tool list`, and show those names in the group's help.

## Public API

- `Group.add_command(cmd, name=None, aliases=None)`: `aliases` is an optional sequence of alternative names.
- `@group.command(aliases=[...])` and `@group.group(aliases=[...])` accept the same argument and register it with `add_command`. (`aliases` is not an argument of the top-level `click.command` / `click.group`.)

## Required behaviour

1. Invoking an alias behaves exactly as if the canonical command name had been typed: the same command runs, `ctx.invoked_subcommand` is the canonical name, and the subcommand's usage path (e.g. `Usage: tool build [OPTIONS]`) uses the canonical name.
2. `group.commands` still contains only canonical names.
3. In the group's help, a command with aliases appears as one row whose label is the canonical name followed by its aliases in registration order, comma separated: `build, b, mk  Build it..`. Commands without aliases are unchanged.
4. A registered command name always wins over an alias with the same text, even if the command was added later.
5. Registration is validated before anything changes: an alias equal to the command's own name, to an already registered command name or to an already registered alias raises `ValueError("Alias '<alias>' is already registered.")` and leaves the group untouched (the command is not registered, no alias of that call is registered).
6. Unknown names still fail with the normal `No such command` error.

## Errors

- `ValueError` with the message above for duplicate aliases.

## Edge cases

- `add_command(other, aliases=["fresh", "b"])` where `b` already exists registers neither `other` nor `fresh`.

## Notes

- Make new public names importable exactly as written in the Public API section.
- Messages must match the text above exactly (including quotes and punctuation).