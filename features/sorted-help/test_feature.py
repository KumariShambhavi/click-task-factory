import re

import click
import pytest
from click.testing import CliRunner


def make_cmd(sort):
    @click.command(sort_options=sort)
    @click.option("--zeta")
    @click.option("--alpha")
    @click.option("--mid")
    def cli(zeta, alpha, mid):
        pass

    return cli


def help_text(cmd, *args):
    result = CliRunner().invoke(cmd, [*args, "--help"])
    assert result.exit_code == 0
    return result.output


def listed(output):
    section = output.split("Options:\n", 1)[1].split("\n\n", 1)[0]
    return re.findall(r"^  (-[^\s,]+)", section, flags=re.MULTILINE)


def test_sort_options_defaults_to_false_and_is_stored():
    assert click.Command("x").sort_options is False
    assert click.Group("g").sort_options is False
    assert click.Command("x", sort_options=True).sort_options is True
    assert click.Group("g", sort_options=True).sort_options is True


@pytest.mark.parametrize("sort", [None, False])
def test_without_sorting_the_declaration_order_is_kept(sort):
    cmd = make_cmd(False) if sort is False else None
    if cmd is None:

        @click.command()
        @click.option("--zeta")
        @click.option("--alpha")
        @click.option("--mid")
        def cmd(zeta, alpha, mid):
            pass

    assert cmd.sort_options is False
    assert listed(help_text(cmd)) == ["--zeta", "--alpha", "--mid", "--help"]


def test_with_sorting_the_options_are_alphabetical():
    assert listed(help_text(make_cmd(True))) == ["--alpha", "--help", "--mid", "--zeta"]


def test_sorting_ignores_case():
    @click.command(sort_options=True)
    @click.option("--Cherry")
    @click.option("--apple")
    @click.option("--Banana")
    def cli(cherry, apple, banana):
        pass

    assert listed(help_text(cli)) == ["--apple", "--Banana", "--Cherry", "--help"]


def test_the_first_declared_name_is_the_key_and_dashes_are_ignored():
    @click.command(sort_options=True)
    @click.option("-z", "--alpha")
    @click.option("-b", "--zebra")
    @click.option("--mid")
    def cli(alpha, zebra, mid):
        pass

    assert listed(help_text(cli)) == ["-b", "--help", "--mid", "-z"]


@pytest.mark.parametrize("flip", [False, True])
def test_options_with_equal_keys_keep_their_declaration_order(flip):
    params = [click.Option(["-v", "first"]), click.Option(["--V", "second"])]
    if flip:
        params.reverse()
    cmd = click.Command("cli", params=params, sort_options=True)
    expected = ["--help", "--V", "-v"] if flip else ["--help", "-v", "--V"]
    assert listed(help_text(cmd)) == expected


def test_hidden_options_stay_hidden():
    @click.command(sort_options=True)
    @click.option("--zeta")
    @click.option("--secret", hidden=True)
    @click.option("--alpha")
    def cli(zeta, secret, alpha):
        pass

    output = help_text(cli)
    assert listed(output) == ["--alpha", "--help", "--zeta"]
    assert "secret" not in output


def test_positional_arguments_are_not_sorted():
    @click.command(sort_options=True)
    @click.argument("zeta", help="last letter")
    @click.argument("alpha", help="first letter")
    @click.option("--b")
    def cli(zeta, alpha, b):
        pass

    section = help_text(cli).split("Positional arguments:\n", 1)[1].lower()
    assert section.index("zeta") < section.index("alpha")


def test_groups_support_sorting_and_subcommands_do_not_inherit_it():
    @click.group(sort_options=True)
    @click.option("--zeta")
    @click.option("--alpha")
    def cli(zeta, alpha):
        pass

    @cli.command()
    @click.option("--zeta")
    @click.option("--alpha")
    def sub(zeta, alpha):
        click.echo("sub")

    assert listed(help_text(cli)) == ["--alpha", "--help", "--zeta"]
    assert listed(help_text(cli, "sub")) == ["--zeta", "--alpha", "--help"]


def test_a_sorted_subcommand_does_not_change_its_group():
    @click.group()
    @click.option("--zeta")
    @click.option("--alpha")
    def cli(zeta, alpha):
        pass

    @cli.command(sort_options=True)
    @click.option("--zeta")
    @click.option("--alpha")
    def sub(zeta, alpha):
        pass

    assert listed(help_text(cli)) == ["--zeta", "--alpha", "--help"]
    assert listed(help_text(cli, "sub")) == ["--alpha", "--help", "--zeta"]


def callback_order(sort, args):
    calls = []

    def record(ctx, param, value):
        calls.append(param.name)

    @click.command(sort_options=sort)
    @click.option("--zeta", callback=record)
    @click.option("--alpha", callback=record)
    @click.option("--mid", callback=record)
    def cli(zeta, alpha, mid):
        pass

    assert CliRunner().invoke(cli, args).exit_code == 0
    return calls


@pytest.mark.parametrize(
    "args",
    [[], ["--mid=1", "--alpha=2"], ["--zeta=1", "--mid=2", "--alpha=3"]],
)
def test_processing_order_is_not_changed(args):
    assert callback_order(True, args) == callback_order(False, args)


def test_only_the_order_of_the_option_rows_changes():
    plain = help_text(make_cmd(False))
    ordered = help_text(make_cmd(True))
    assert plain != ordered
    assert sorted(plain.splitlines()) == sorted(ordered.splitlines())


def test_info_dict_is_unchanged():
    def build(sort):
        return click.Command(
            "c",
            params=[click.Option(["--b"]), click.Option(["--a"])],
            sort_options=sort,
        )

    a, b = build(True), build(False)
    assert a.to_info_dict(click.Context(a)) == b.to_info_dict(click.Context(b))
