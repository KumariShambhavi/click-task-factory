import copy

import click
import pytest
from click.testing import CliRunner


def make_cli(**option_kwargs):
    @click.command()
    @click.option("--tag", multiple=True, **option_kwargs)
    def cli(tag):
        click.echo(",".join(tag) if tag else "-")

    return cli


def tags(n):
    return ["--tag=t"] * n


def invoke(cli, args, **kwargs):
    return CliRunner().invoke(cli, args, **kwargs)


def test_limits_are_stored_as_attributes():
    opt = click.Option(["--x"], multiple=True, min_count=1, max_count=3)
    assert (opt.min_count, opt.max_count) == (1, 3)
    plain = click.Option(["--x"], multiple=True)
    assert (plain.min_count, plain.max_count) == (None, None)


@pytest.mark.parametrize(
    ("low", "high", "n"),
    [
        (2, 3, 2),
        (2, 3, 3),
        (None, 3, 0),
        (None, 3, 1),
        (2, None, 2),
        (2, None, 10),
        (1, 1, 1),
        (0, 0, 0),
        (0, None, 1),
        (None, None, 5),
    ],
)
def test_counts_inside_the_limits_are_accepted(low, high, n):
    result = invoke(make_cli(min_count=low, max_count=high), tags(n))
    assert result.exit_code == 0
    assert result.output.strip() == (",".join(["t"] * n) or "-")


@pytest.mark.parametrize(("low", "n"), [(2, 1), (3, 2), (5, 1), (4, 3)])
def test_too_few_values_is_a_usage_error(low, n):
    result = invoke(make_cli(min_count=low), tags(n))
    assert result.exit_code == 2
    expected = f"Invalid value for '--tag': Expected at least {low} values, got {n}."
    assert expected in result.output
    assert "Traceback" not in result.output


@pytest.mark.parametrize(
    ("high", "n", "message"),
    [
        (3, 4, "Expected at most 3 values, got 4."),
        (1, 2, "Expected at most 1 value, got 2."),
        (0, 1, "Expected at most 0 values, got 1."),
        (2, 5, "Expected at most 2 values, got 5."),
    ],
)
def test_too_many_values_is_a_usage_error(high, n, message):
    result = invoke(make_cli(max_count=high), tags(n))
    assert result.exit_code == 2
    assert f"Invalid value for '--tag': {message}" in result.output
    assert "Traceback" not in result.output


def test_both_limits_report_the_one_that_is_violated():
    cli = make_cli(min_count=2, max_count=3)
    few = invoke(cli, tags(1))
    assert few.exit_code == 2
    assert "Expected at least 2 values, got 1." in few.output
    many = invoke(cli, tags(5))
    assert many.exit_code == 2
    assert "Expected at most 3 values, got 5." in many.output


def test_an_option_without_values_is_not_checked():
    result = invoke(make_cli(min_count=2), [])
    assert result.exit_code == 0
    assert result.output.strip() == "-"


def test_required_option_is_still_enforced():
    result = invoke(make_cli(required=True, min_count=2), [])
    assert result.exit_code == 2
    assert "Missing option '--tag'" in result.output


def test_values_from_an_environment_variable_are_counted():
    cli = make_cli(envvar="TAGS", max_count=3)
    assert invoke(cli, [], env={"TAGS": "a b c"}).exit_code == 0
    result = invoke(cli, [], env={"TAGS": "a b c d"})
    assert result.exit_code == 2
    assert "Expected at most 3 values, got 4." in result.output
    cli = make_cli(envvar="TAGS", min_count=2)
    result = invoke(cli, [], env={"TAGS": "a"})
    assert result.exit_code == 2
    assert "Expected at least 2 values, got 1." in result.output


def test_default_values_are_counted():
    few = invoke(make_cli(min_count=2, default=["a"]), [])
    assert few.exit_code == 2
    assert "Expected at least 2 values, got 1." in few.output
    many = invoke(make_cli(max_count=2, default=["a", "b", "c"]), [])
    assert many.exit_code == 2
    assert "Expected at most 2 values, got 3." in many.output
    fine = invoke(make_cli(min_count=2, max_count=3, default=["a", "b"]), [])
    assert fine.exit_code == 0
    assert fine.output.strip() == "a,b"


def test_command_line_values_replace_the_default_before_counting():
    result = invoke(make_cli(min_count=2, default=["a"]), tags(2))
    assert result.exit_code == 0
    assert result.output.strip() == "t,t"


def test_each_occurrence_counts_once_with_nargs():
    @click.command()
    @click.option("--pair", nargs=2, multiple=True, max_count=2)
    def cli(pair):
        click.echo(repr(pair))

    ok = invoke(cli, ["--pair", "a", "b", "--pair", "c", "d"])
    assert ok.exit_code == 0
    assert ok.output.strip() == "(('a', 'b'), ('c', 'd'))"
    bad = invoke(cli, ["--pair", "a", "b"] * 3)
    assert bad.exit_code == 2
    assert "Invalid value for '--pair': Expected at most 2 values, got 3." in bad.output


def test_converted_values_are_counted():
    @click.command()
    @click.option("--n", type=int, multiple=True, min_count=2)
    def cli(n):
        click.echo(repr(n))

    assert invoke(cli, ["--n=1", "--n=2"]).output.strip() == "(1, 2)"
    assert "Expected at least 2 values, got 1." in invoke(cli, ["--n=1"]).output


def test_check_runs_before_the_callback():
    seen = []

    def callback(ctx, param, value):
        seen.append(value)
        return value

    @click.command()
    @click.option("--tag", multiple=True, max_count=2, callback=callback)
    def cli(tag):
        pass

    assert invoke(cli, tags(3)).exit_code == 2
    assert seen == []
    assert invoke(cli, tags(2)).exit_code == 0
    assert seen == [("t", "t")]


BAD_CONFIGURATIONS = [
    ({"min_count": 1}, TypeError),
    ({"max_count": 1}, TypeError),
    ({"multiple": True, "min_count": -1}, ValueError),
    ({"multiple": True, "max_count": -1}, ValueError),
    ({"multiple": True, "min_count": 3, "max_count": 2}, ValueError),
    ({"multiple": True, "min_count": True}, TypeError),
    ({"multiple": True, "max_count": 2.5}, TypeError),
    ({"multiple": True, "min_count": "2"}, TypeError),
]


@pytest.mark.parametrize(("kwargs", "error"), BAD_CONFIGURATIONS)
def test_bad_configuration_is_rejected_when_the_option_is_created(kwargs, error):
    # The arguments themselves must be accepted when they are valid.
    valid = click.Option(["--ok"], multiple=True, min_count=0, max_count=5)
    assert (valid.min_count, valid.max_count) == (0, 5)
    with pytest.raises(error):
        click.Option(["--x"], **kwargs)
    with pytest.raises(error):
        click.option("--x", **kwargs)(lambda: None)


def test_info_dict_is_unchanged():
    plain = click.Option(["--x"], multiple=True).to_info_dict()
    limited = click.Option(
        ["--x"], multiple=True, min_count=1, max_count=2
    ).to_info_dict()
    assert limited == plain


def test_help_output_is_unchanged():
    limited = invoke(make_cli(min_count=1, max_count=2), ["--help"])
    plain = invoke(make_cli(), ["--help"])
    assert limited.exit_code == 0
    assert limited.output == plain.output


def test_limits_survive_a_deepcopy():
    cli = make_cli(min_count=1, max_count=2)
    clone = copy.deepcopy(cli)
    assert invoke(clone, tags(3)).exit_code == 2
    assert invoke(clone, tags(2)).exit_code == 0
    opt = copy.deepcopy(click.Option(["--x"], multiple=True, min_count=1, max_count=2))
    assert (opt.min_count, opt.max_count) == (1, 2)


def test_an_explicit_empty_default_is_not_checked():
    for empty in ((), []):
        result = invoke(make_cli(min_count=2, default=empty), [])
        assert result.exit_code == 0
        assert result.output.strip() == "-"
