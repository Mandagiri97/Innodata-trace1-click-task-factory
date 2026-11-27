# Add click.format_table for plain-text tables

The repository at `/app` is [Click](...), a Python toolkit for building command-line interfaces (source in `src/click/`). Implement the feature below. All existing behaviour must keep working. No network access is needed or available to the feature.

## Summary

CLI tools frequently print tabular data. Add `click.format_table`, a pure function that lays rows out as an aligned plain-text table and returns it as a string.

## Public API

- `click.format_table(rows, headers=None, align=None) -> str` (also `click.termui.format_table`).
- `rows`: an iterable of sequences. `headers`: optional sequence. `align`: optional sequence with `"left"` or `"right"` for each column.

## Required behaviour

1. Every cell, including headers, is converted with `str()`. Rows may be any iterable, including a generator.
2. Each column is as wide as its widest cell (headers included). Width is measured without ANSI styling, so styled text does not widen a column (use the same notion of terminal length that Click already uses elsewhere).
3. Columns are joined with exactly two spaces. Cells are padded on the right for `left` alignment (default) and on the left for `right`. Headers use their column's alignment.
4. If headers are given, the first output line holds the headers and the second a separator made of `-` repeated to each column width, joined with two spaces. No headers means no separator line.
5. Trailing whitespace is removed from every line. Lines are joined with `\n` and the result has no trailing newline.
6. No rows and no headers gives `""`. Headers with no rows gives the header line and separator only.
7. Example: `format_table([["apple", 3], ["fig", 12]], headers=["name", "qty"])` returns `"name  qty\n----  ---\napple  3\nfig    12"`.

## Errors

- `ValueError("All rows must have the same number of columns.")` if any row (or the headers) differs in length from the others.
- `ValueError("align must have one entry per column.")` if `align` has the wrong length.
- `ValueError("Invalid alignment 'center'; expected 'left' or 'right'.")` for any other alignment value (with that value in the message).

## Edge cases

- A header wider than every cell sets the column width.
- An empty last cell leaves no trailing spaces on its line.

## Notes

- Make new public names importable exactly as written in the Public API section.
- Messages must match the text above exactly (including quotes and punctuation).