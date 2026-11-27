# Add a ByteSize parameter type for human-readable sizes


The repository at `/app` is Click, a Python toolkit for building command-line interfaces (source in `src/click/`). Implement the feature below. All existing behaviour must keep working. No network access is needed or available to the feature.

## Summary

Command-line tools often accept sizes such as `10KB` or `1.5MiB`. Add a new parameter type, `click.ByteSize`, that converts such text into an integer number of bytes.

## Public API

- `click.ByteSize` (also reachable as `click.types.ByteSize`): a subclass of `click.ParamType`, constructed with no arguments, with `name = "bytes"` (so the default metavar in help output is `BYTES`).
- `ByteSize().convert(value, param, ctx) -> int`.

## Required behaviour

1. Text is a non-negative number followed by an optional unit. Whitespace around the whole text and between the number and the unit is ignored, and unit names are case-insensitive.
2. The number is digits with an optional fractional part (`1.5`). Signs, thousands separators and exponents are not accepted.
3. No unit or `B` means bytes (x1). Decimal units: `KB`, `MB`, `GB`, `TB` are powers of 1000. Binary units: `KiB`, `MiB`, `GiB`, `TiB` are powers of 1024.
4. The result is a plain `int` equal to number x unit computed exactly (no floating-point rounding). If the product is not a whole number of bytes the value is invalid (`1.5B` is invalid, `0.5KB` is 500).
5. A value that is already an `int` is returned unchanged. String defaults are converted like any other input.
6. The type works for options, arguments and `nargs=-1` arguments like any other parameter type.

## Errors

- Invalid input fails through the normal parameter-failure path with the message `{value!r} is not a valid byte size.`, where `value` is the input with surrounding whitespace removed. For an option this produces e.g. `Invalid value for '--limit': '10XB' is not a valid byte size.` and exit code 2.

## Edge cases

- `abc`, `10XB`, `-5KB`, `1.5B`, `KB`, the empty string, `1,5KB`, `1 2KB` and `0.0001KB` are all invalid.
- `1.25GiB` is `1342177280`; `1tib` is `1099511627776`.

## Notes

- Make new public names importable exactly as written in the Public API section.
- Messages must match the text above exactly (including quotes and punctuation).