import click
import pytest
from click.testing import CliRunner


def error_line(result):
    return result.output.strip().splitlines()[-1]


def make_cli(**json_kwargs):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["csv"], **json_kwargs)
    @click.option("--csv", is_flag=True, envvar="TOOL_CSV")
    def cli(as_json, csv):
        click.echo(f"json={as_json} csv={csv}")

    return cli


def test_conflicting_options_give_usage_error():
    result = CliRunner().invoke(make_cli(), ["--json", "--csv"])
    assert result.exit_code == 2
    assert error_line(result) == "Error: Option '--json' cannot be used together with '--csv'."


def test_error_is_independent_of_command_line_order():
    result = CliRunner().invoke(make_cli(), ["--csv", "--json"])
    assert result.exit_code == 2
    assert error_line(result) == "Error: Option '--json' cannot be used together with '--csv'."


def test_single_options_still_work():
    runner = CliRunner()
    assert runner.invoke(make_cli(), ["--json"]).output.strip() == "json=True csv=False"
    assert runner.invoke(make_cli(), ["--csv"]).output.strip() == "json=False csv=True"
    assert runner.invoke(make_cli(), []).exit_code == 0


def test_environment_value_of_other_option_is_not_a_conflict():
    result = CliRunner().invoke(make_cli(), ["--json"], env={"TOOL_CSV": "1"})
    assert result.exit_code == 0
    assert result.output.strip() == "json=True csv=True"


def test_first_supplied_name_in_declared_order_is_reported():
    @click.command()
    @click.option("--json", is_flag=True, conflicts_with=["csv", "yaml"])
    @click.option("--csv", is_flag=True)
    @click.option("--yaml", is_flag=True)
    def cli(json, csv, yaml):
        pass

    runner = CliRunner()
    only_yaml = runner.invoke(cli, ["--yaml", "--json"])
    assert error_line(only_yaml) == "Error: Option '--json' cannot be used together with '--yaml'."
    both = runner.invoke(cli, ["--yaml", "--csv", "--json"])
    assert error_line(both) == "Error: Option '--json' cannot be used together with '--csv'."


def test_both_sides_may_declare_the_conflict():
    @click.command()
    @click.option("--a", is_flag=True, conflicts_with=["b"])
    @click.option("--b", is_flag=True, conflicts_with=["a"])
    def cli(a, b):
        pass

    result = CliRunner().invoke(cli, ["--a", "--b"])
    assert result.exit_code == 2
    assert error_line(result).startswith("Error: Option '--")
    assert error_line(result).endswith(".")
    assert "cannot be used together with" in error_line(result)


def test_other_option_is_referenced_by_parameter_name_but_shown_by_its_flag():
    @click.command()
    @click.option("--json", is_flag=True, conflicts_with=["fmt"])
    @click.option("--format", "-f", "fmt")
    def cli(json, fmt):
        pass

    result = CliRunner().invoke(cli, ["--json", "-f", "x"])
    assert error_line(result) == "Error: Option '--json' cannot be used together with '--format'."


def test_unknown_names_are_ignored():
    @click.command()
    @click.option("--json", is_flag=True, conflicts_with=["nope"])
    def cli(json):
        click.echo("ok")

    assert CliRunner().invoke(cli, ["--json"]).output.strip() == "ok"


def test_conflicts_with_must_not_be_a_plain_string():
    with pytest.raises(TypeError,match="^'conflicts_with' must be a sequence of parameter names\\.$", ):
        click.Option(["--json"], conflicts_with="csv")


def test_attribute_is_a_tuple_and_defaults_to_empty():
    assert click.Option(["--x"]).conflicts_with == ()
    assert click.Option(["--x"], conflicts_with=["y", "z"]).conflicts_with == ("y", "z")


def test_conflict_error_shows_usage_and_help_hint():
    result = CliRunner().invoke(make_cli(), ["--json", "--csv"])
    assert "Usage:" in result.output
    assert "Try " in result.output and "'--help' for help." in result.output
