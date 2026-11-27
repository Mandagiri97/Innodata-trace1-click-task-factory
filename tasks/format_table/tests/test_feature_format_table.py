import click
import pytest


def test_basic_table_with_headers():
    out = click.format_table([["apple", 3], ["fig", 12]], headers=["name", "qty"])
    assert out == "name   qty\n-----  ---\napple  3\nfig    12"


def test_right_alignment_applies_to_headers_and_cells():
    out = click.format_table(
        [["a", 1], ["bb", 22]], headers=["n", "num"], align=["left", "right"]
    )
    assert out == "n   num\n--  ---\na    1\nbb  22"


def test_without_headers_there_is_no_separator_line():
    assert click.format_table([["a", "b"], ["ccc", "d"]]) == "a   b\nccc d"


def test_cells_are_converted_with_str_and_rows_may_be_any_iterable():
    rows = ((i, i * 2) for i in range(1, 3))
    assert click.format_table(rows) == "1  2\n2  4"


def test_trailing_whitespace_is_stripped_and_no_trailing_newline():
    out = click.format_table([["x", ""], ["yy", "z"]])
    assert out == "x\nyy  z"
    assert not out.endswith("\n")
    assert all(line == line.rstrip() for line in out.split("\n"))


def test_empty_inputs():
    assert click.format_table([]) == ""
    assert click.format_table([], headers=["a", "bb"]) == "a  bb\n-  --"


def test_header_wider_than_cells_sets_the_width():
    assert click.format_table([["1"]], headers=["long header"]) == (
        "long header\n-----------\n1"
    )


def test_ansi_styling_does_not_count_towards_width():
    styled = click.style("ab", fg="red")
    out = click.format_table([[styled, "x"], ["c", "y"]])
    assert click.unstyle(out) == "ab x\nc  y"


def test_row_length_mismatch_raises_value_error():
    with pytest.raises(ValueError, match="^All rows must have the same number of columns\\.$"):
        click.format_table([["a", "b"], ["c"]])
    with pytest.raises(ValueError, match="^All rows must have the same number of columns\\.$"):
        click.format_table([["a", "b"]], headers=["only"])


def test_align_validation():
    with pytest.raises(ValueError, match="^align must have one entry per column\\.$"):
        click.format_table([["a", "b"]], align=["left"])
    with pytest.raises(ValueError, match="^Invalid alignment 'center'; expected 'left' or 'right'\\.$"):
        click.format_table([["a"]], align=["center"])


def test_exported_in_click_and_termui():
    assert click.format_table is click.termui.format_table


