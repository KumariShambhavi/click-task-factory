import copy

import click
import pytest
from click.testing import CliRunner


def make_cli(conflicts=("csv",), **csv_kwargs):
    @click.command()
    @click.option("--json", is_flag=True, conflicts_with=conflicts)
    @click.option("--csv", is_flag=True, **csv_kwargs)
    def cli(json, csv):
        click.echo(f"json={json} csv={csv}")

    return cli


def invoke(cli, args, **kwargs):
    return CliRunner().invoke(cli, args, **kwargs)


CONFLICT = "Error: Option '--json' cannot be used together with '--csv'."


def test_conflicts_with_is_stored_as_a_tuple():
    assert click.Option(["--x"]).conflicts_with == ()
    assert click.Option(["--x"], conflicts_with=["y", "z"]).conflicts_with == ("y", "z")
    assert click.Option(["--x"], conflicts_with=("y",)).conflicts_with == ("y",)


@pytest.mark.parametrize("args", [[], ["--json"], ["--csv"]])
def test_using_only_one_of_two_conflicting_options_is_fine(args):
    result = invoke(make_cli(), args)
    assert result.exit_code == 0


@pytest.mark.parametrize("args", [["--json", "--csv"], ["--csv", "--json"]])
def test_using_both_is_a_usage_error_in_either_order(args):
    result = invoke(make_cli(), args)
    assert result.exit_code == 2
    assert CONFLICT in result.output
    assert "Usage:" in result.output
    assert "Traceback" not in result.output


@pytest.mark.parametrize("args", [["--json", "--csv"], ["--csv", "--json"]])
def test_declaring_the_conflict_on_either_option_is_enough(args):
    @click.command()
    @click.option("--json", is_flag=True)
    @click.option("--csv", is_flag=True, conflicts_with=["json"])
    def cli(json, csv):
        pass

    result = invoke(cli, args)
    assert result.exit_code == 2
    assert "Error: Option '--csv' cannot be used together with '--json'." in result.output


def test_the_value_of_a_flag_does_not_matter():
    @click.command()
    @click.option("--json", is_flag=True, conflicts_with=["csv"])
    @click.option("--csv/--no-csv", default=False)
    def cli(json, csv):
        pass

    result = invoke(cli, ["--json", "--no-csv"])
    assert result.exit_code == 2
    assert CONFLICT in result.output


def test_a_default_does_not_count_as_use():
    @click.command()
    @click.option("--a", default="x", conflicts_with=["b"])
    @click.option("--b", default="y")
    def cli(a, b):
        click.echo(f"{a}{b}")

    assert invoke(cli, []).output.strip() == "xy"
    result = invoke(cli, ["--b=1"])
    assert result.exit_code == 0
    assert result.output.strip() == "x1"
    assert invoke(cli, ["--a=1"]).exit_code == 0


def test_an_environment_variable_does_not_count_as_use():
    result = invoke(make_cli(envvar="CSV_MODE"), ["--json"], env={"CSV_MODE": "1"})
    assert result.exit_code == 0
    assert result.output.strip() == "json=True csv=True"

    @click.command()
    @click.option("--a", envvar="A_MODE", conflicts_with=["b"])
    @click.option("--b")
    def cli(a, b):
        click.echo(f"{a}|{b}")

    result = invoke(cli, ["--b=1"], env={"A_MODE": "x"})
    assert result.exit_code == 0
    assert result.output.strip() == "x|1"


def test_a_default_map_value_does_not_count_as_use():
    result = invoke(make_cli(), ["--json"], default_map={"csv": True})
    assert result.exit_code == 0
    assert result.output.strip() == "json=True csv=True"


def test_names_of_unknown_options_are_ignored():
    @click.command()
    @click.option("--a", conflicts_with=["nope", "also_nope"])
    def cli(a):
        click.echo("ok")

    result = invoke(cli, ["--a=1"])
    assert result.exit_code == 0
    assert result.output.strip() == "ok"


def test_with_several_conflicts_the_first_listed_name_used_is_reported():
    @click.command()
    @click.option("--a", conflicts_with=("c", "b"))
    @click.option("--b")
    @click.option("--c")
    def cli(a, b, c):
        pass

    both = invoke(cli, ["--b=2", "--a=1", "--c=3"])
    assert both.exit_code == 2
    assert "Error: Option '--a' cannot be used together with '--c'." in both.output
    only_b = invoke(cli, ["--a=1", "--b=2"])
    assert only_b.exit_code == 2
    assert "Error: Option '--a' cannot be used together with '--b'." in only_b.output
    assert invoke(cli, ["--b=2", "--c=3"]).exit_code == 0


def test_when_both_options_declare_the_conflict_the_first_declared_is_reported():
    @click.command()
    @click.option("--x", conflicts_with=["y"])
    @click.option("--y", conflicts_with=["x"])
    def cli(x, y):
        pass

    for args in (["--x=1", "--y=1"], ["--y=1", "--x=1"]):
        result = invoke(cli, args)
        assert result.exit_code == 2
        assert "Error: Option '--x' cannot be used together with '--y'." in result.output


def test_options_are_named_by_the_first_name_in_their_declaration():
    @click.command()
    @click.option("-j", "--json", is_flag=True, conflicts_with=["csv"])
    @click.option("-c", "--csv", is_flag=True)
    def cli(json, csv):
        pass

    result = invoke(cli, ["--json", "--csv"])
    assert result.exit_code == 2
    assert "Error: Option '-j' cannot be used together with '-c'." in result.output


def test_a_repeated_option_counts_as_used_once():
    @click.command()
    @click.option("--tag", multiple=True, conflicts_with=["other"])
    @click.option("--other")
    def cli(tag, other):
        click.echo(len(tag))

    ok = invoke(cli, ["--tag=a", "--tag=b"])
    assert ok.exit_code == 0
    assert ok.output.strip() == "2"
    bad = invoke(cli, ["--tag=a", "--tag=b", "--other=1"])
    assert bad.exit_code == 2
    assert bad.output.count("cannot be used together") == 1


def test_help_still_works_when_conflicting_options_are_given():
    result = invoke(make_cli(), ["--help", "--json", "--csv"])
    assert result.exit_code == 0
    assert "Usage:" in result.output
    assert "Error" not in result.output


def test_the_function_is_not_called_when_the_rule_is_broken():
    calls = []

    @click.command()
    @click.option("--a", conflicts_with=["b"])
    @click.option("--b")
    def cli(a, b):
        calls.append((a, b))

    assert invoke(cli, ["--a=1", "--b=2"]).exit_code == 2
    assert calls == []
    assert invoke(cli, ["--a=1"]).exit_code == 0
    assert calls == [("1", None)]


def test_conflicts_between_group_and_subcommand_options():
    @click.group()
    @click.option("--a", conflicts_with=["b"])
    @click.option("--b")
    def cli(a, b):
        pass

    @cli.command()
    def sub():
        click.echo("sub")

    @cli.command()
    @click.option("--p", conflicts_with=["q"])
    @click.option("--q")
    def sub2(p, q):
        click.echo("sub2")

    bad = invoke(cli, ["--a=1", "--b=2", "sub"])
    assert bad.exit_code == 2
    assert "Error: Option '--a' cannot be used together with '--b'." in bad.output
    ok = invoke(cli, ["--a=1", "sub"])
    assert ok.exit_code == 0
    assert ok.output.strip() == "sub"
    bad_sub = invoke(cli, ["sub2", "--p=1", "--q=2"])
    assert bad_sub.exit_code == 2
    assert "Error: Option '--p' cannot be used together with '--q'." in bad_sub.output


def test_resilient_parsing_does_not_fail():
    make_cli().make_context("cli", ["--json", "--csv"], resilient_parsing=True)


BAD = [
    ("b", TypeError),
    (["b", 1], TypeError),
    ([1], TypeError),
    (None, TypeError),
    (["x"], ValueError),
    (("y", "x"), ValueError),
]


@pytest.mark.parametrize(("value", "error"), BAD)
def test_bad_configuration_is_rejected_when_the_option_is_created(value, error):
    valid = click.Option(["--x"], conflicts_with=["y"])
    assert valid.conflicts_with == ("y",)
    with pytest.raises(error):
        click.Option(["--x"], conflicts_with=value)
    with pytest.raises(error):
        click.option("--x", conflicts_with=value)(lambda: None)


def test_info_dict_is_unchanged():
    plain = click.Option(["--x"]).to_info_dict()
    limited = click.Option(["--x"], conflicts_with=["y"]).to_info_dict()
    assert limited == plain


def test_help_output_is_unchanged():
    with_conflicts = invoke(make_cli(), ["--help"])
    without = invoke(make_cli(conflicts=()), ["--help"])
    assert with_conflicts.exit_code == 0
    assert with_conflicts.output == without.output


def test_conflicts_survive_a_deepcopy():
    clone = copy.deepcopy(make_cli())
    assert invoke(clone, ["--json", "--csv"]).exit_code == 2
    assert invoke(clone, ["--json"]).exit_code == 0
    opt = copy.deepcopy(click.Option(["--x"], conflicts_with=["y"]))
    assert opt.conflicts_with == ("y",)
