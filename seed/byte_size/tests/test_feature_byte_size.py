import click
import pytest
from click.testing import CliRunner

def _run(value, **opt_kwargs):
    @click.command()
    @click.option("--limit", type=click.ByteSize(), **opt_kwargs)
    def cli(limit):
        click.echo(repr(limit))

    return CliRunner().invoke(cli, [] if value is None else ["--limit", value])

def test_valid_sizes_convert_to_int_bytes():
    cases = {
        "0": 0,
        "512": 512,
        "10B": 10,
        "10KB": 10_000,
        "10 kb": 10_000,
        "2GB": 2_000_000_000,
        "1KiB": 1024,
        "1.5MiB": 1_572_864,
        "1tib": 1024**4,
        " 3 MB ": 3_000_000,
        "0.5KB": 500,
        "1.25GiB": 1_342_177_280,
        "3KiB": 3072,
        "4MB": 4_000_000,
        "5GiB": 5 * 1024**3,
        "1TB": 10**12,
        "1TiB": 1024**4,
        "7 B": 7,
    }
    for text, expected in cases.items():
        result = _run(text)
        assert result.exit_code == 0, (text, result.output)
        assert result.output.strip() == str(expected), text

def test_result_is_a_plain_int():
    value = click.ByteSize().convert("1KiB", None, None)
    assert value == 1024
    assert type(value) is int

def test_int_input_passes_through_unchanged():
    assert click.ByteSize().convert(2048, None, None) == 2048

def test_invalid_sizes_fail_with_usage_error():
    for text in ["abc", "10XB", "-5KB", "1.5B", "KB", "", "1,5KB", "1 2KB", "0.0001KB"]:
        result = _run(text)
        assert result.exit_code == 2, text
        expected = f"Error: Invalid value for '--limit': {text.strip()!r} is not a valid byte size."
        assert result.output.strip().splitlines()[-1] == expected, text

def test_error_message_is_attached_to_the_option():
    result = _run("10XB")
    last = result.output.strip().splitlines()[-1]
    assert last == "Error: Invalid value for '--limit': '10XB' is not a valid byte size."

def test_default_is_converted_by_the_type():
    result = _run(None, default="1KiB")
    assert result.exit_code == 0
    assert result.output.strip() == "1024"

def test_type_name_and_metavar():
    assert click.ByteSize().name == "bytes"

    @click.command()
    @click.option("--limit", type=click.ByteSize())
    def cli(limit):
        pass

    assert "--limit BYTES" in CliRunner().invoke(cli, ["--help"]).output

def test_works_as_argument_and_with_multiple():
    @click.command()
    @click.argument("sizes", type=click.ByteSize(), nargs=-1)
    def cli(sizes):
        click.echo(",".join(str(s) for s in sizes))

    result = CliRunner().invoke(cli, ["1KB", "1KiB", "7"])
    assert result.output.strip() == "1000,1024,7"

def test_exported_from_click_and_types():
    assert click.ByteSize is click.types.ByteSize
    assert isinstance(click.ByteSize(), click.ParamType)
