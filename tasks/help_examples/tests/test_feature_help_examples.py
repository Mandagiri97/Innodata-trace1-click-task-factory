
import click
from click.testing import CliRunner


def test_examples_section_is_rendered_one_per_line():
    @click.command(examples=["tool run --fast", "tool run --slow"])
    def cli():
        pass

    output = CliRunner().invoke(cli, ["--help"]).output
    assert "\nExamples:\n  tool run --fast\n  tool run --slow\n" in output


def test_section_goes_after_options_and_before_epilog():
    @click.command(examples=["tool go"], epilog="See the docs.")
    @click.option("--x")
    def cli():
        pass

    output = CliRunner().invoke(cli, ["--help"]).output
    assert output.index("Options:") < output.index("Examples:") < output.index("See the docs.")


def test_prog_placeholder_is_replaced_with_command_path():
    @click.group()
    def cli():
        pass

    @cli.command(examples=["{prog} --flag", "{prog} again"])
    @click.option("--flag", is_flag=True)
    def sub(flag):
        pass

    output = CliRunner().invoke(cli, ["sub", "--help"], prog_name="tool").output
    assert "  tool sub --flag\n  tool sub again\n" in output


def test_long_examples_are_not_wrapped():
    long_example = "tool " + "very-long-argument " * 8 + "end"
    assert len(long_example) > 100

    @click.command(examples=[long_example])
    def cli():
        pass

    output = CliRunner().invoke(cli, ["--help"]).output
    assert f"  {long_example}\n" in output


def test_no_examples_means_no_section():
    @click.command()
    def cli():
        pass

    assert "Examples" not in CliRunner().invoke(cli, ["--help"]).output
    assert cli.examples == []


def test_groups_show_examples_after_the_commands_section():
    @click.group(examples=["tool build"])
    def cli():
        pass

    @cli.command()
    def build():
        pass

    output = CliRunner().invoke(cli, ["--help"]).output
    assert output.index("Commands:") < output.index("Examples:")
    assert "  tool build\n" in output


def test_any_sequence_is_accepted_and_stored_as_list():
    cmd = click.Command("c", examples=("a", "b"))
    assert cmd.examples == ["a", "b"]


def test_info_dict_is_unchanged():
    cmd = click.Command("c", examples=["a"])
    ctx = click.Context(cmd)
    assert "examples" not in cmd.to_info_dict(ctx)

