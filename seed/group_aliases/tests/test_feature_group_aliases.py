import click
import pytest
from click.testing import CliRunner


def make_group():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["b", "mk"], help="Build it.")
    def build():
        click.echo("building")

    @cli.command(help="Deploy it.")
    def deploy():
        click.echo("deploying")

    return cli


def test_aliases_run_the_same_command():
    runner = CliRunner()
    for name in ["build", "b", "mk"]:
        result = runner.invoke(make_group(), [name])
        assert result.exit_code == 0, name
        assert result.output.strip() == "building"


def test_add_command_accepts_aliases():
    group = click.Group("g")
    cmd = click.Command("serve", callback=lambda: click.echo("served"))
    group.add_command(cmd, aliases=["s"])
    assert CliRunner().invoke(group, ["s"]).output.strip() == "served"
    assert list(group.commands) == ["serve"]


def test_invoked_subcommand_is_the_canonical_name():
    @click.group()
    @click.pass_context
    def cli(ctx):
        click.echo(f"sub={ctx.invoked_subcommand}")

    @cli.command(aliases=["b"])
    def build():
        pass

    assert CliRunner().invoke(cli, ["b"]).output.splitlines()[0] == "sub=build"


def test_help_lists_command_with_its_aliases_in_one_row():
    output = CliRunner().invoke(make_group(), ["--help"]).output
    assert "build, b, mk  Build it." in output
    assert "deploy" in output
    assert output.count("Build it.") == 1

def test_usage_path_uses_the_canonical_name():
    result = CliRunner().invoke(make_group(), ["mk", "--help"], prog_name="tool")
    assert "Usage: tool build [OPTIONS]" in result.output

def test_duplicate_alias_is_rejected_without_partial_registration():
    group = make_group()
    other = click.Command("other")

    with pytest.raises(ValueError, match=r"^Alias 'b' is already registered\.$"):
        group.add_command(other, aliases=["fresh", "b"])

    assert "other" not in group.commands
    assert CliRunner().invoke(group, ["fresh"]).exit_code == 2

def test_alias_equal_to_existing_command_or_own_name_is_rejected():
    group = make_group()

    with pytest.raises(ValueError, match=r"^Alias 'deploy' is already registered\.$"):
        group.add_command(click.Command("x"), aliases=["deploy"])

    with pytest.raises(ValueError, match=r"^Alias 'y' is already registered\.$"):
        group.add_command(click.Command("y"), aliases=["y"])

def test_registered_command_name_wins_over_an_alias():
    group = make_group()
    group.add_command(click.Command("b", callback=lambda: click.echo("real b")))
    assert CliRunner().invoke(group, ["b"]).output.strip() == "real b"

def test_nested_group_decorator_supports_aliases():
    @click.group()
    def cli():
        pass

    @cli.group(aliases=["rm"])
    def remove():
        pass

    @remove.command()
    def all():
        click.echo("removed all")

    result = CliRunner().invoke(cli, ["rm", "all"])
    assert result.output.strip() == "removed all"

def test_unknown_names_still_fail_normally():
    result = CliRunner().invoke(make_group(), ["zzz"])
    assert result.exit_code == 2
    assert "No such command 'zzz'." in result.output
