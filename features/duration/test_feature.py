from datetime import timedelta

import click
import pytest
from click.testing import CliRunner


def make_cli(**option_kwargs):
    @click.command()
    @click.option("--wait", type=click.DURATION, **option_kwargs)
    def cli(wait):
        click.echo(f"{type(wait).__name__}:{wait.days}:{wait.seconds}")

    return cli


def expected(delta):
    return f"timedelta:{delta.days}:{delta.seconds}"


VALID = [
    ("90m", timedelta(minutes=90)),
    ("2h30m", timedelta(hours=2, minutes=30)),
    ("1d12h", timedelta(days=1, hours=12)),
    ("45s", timedelta(seconds=45)),
    ("0s", timedelta(0)),
    ("0d0h0m0s", timedelta(0)),
    ("1d2h3m4s", timedelta(days=1, hours=2, minutes=3, seconds=4)),
    ("48h", timedelta(hours=48)),
    ("08h", timedelta(hours=8)),
    ("1d30s", timedelta(days=1, seconds=30)),
    ("999999999d", timedelta(days=999999999)),
]

INVALID = [
    "",
    "90",
    "5x",
    "30m2h",
    "1h1h",
    "1 h",
    "1h 30m",
    "-5m",
    "+5m",
    "1.5h",
    "1H",
    "h",
    "m5",
    "abc",
    "1d-1h",
    "1000000000d",
    "\u0662h",
]


def test_duration_is_exported():
    assert hasattr(click, "DURATION")


@pytest.mark.parametrize(("text", "delta"), VALID)
def test_valid_values_convert_to_timedelta(text, delta):
    result = CliRunner().invoke(make_cli(), [f"--wait={text}"])
    assert result.exit_code == 0
    assert result.output.strip() == expected(delta)


def test_surrounding_whitespace_is_stripped():
    result = CliRunner().invoke(make_cli(), ["--wait= 45s "])
    assert result.exit_code == 0
    assert result.output.strip() == expected(timedelta(seconds=45))


@pytest.mark.parametrize("default", ["30m", timedelta(minutes=30)])
def test_defaults_are_converted(default):
    result = CliRunner().invoke(make_cli(default=default), [])
    assert result.exit_code == 0
    assert result.output.strip() == expected(timedelta(minutes=30))


@pytest.mark.parametrize("text", INVALID)
def test_invalid_values_are_rejected_with_a_usage_error(text):
    result = CliRunner().invoke(make_cli(), [f"--wait={text}"])
    assert result.exit_code == 2
    assert "is not a valid duration." in result.output
    assert "Traceback" not in result.output


def test_error_message_quotes_the_value():
    result = CliRunner().invoke(make_cli(), ["--wait=30m2h"])
    assert "Invalid value for '--wait': '30m2h' is not a valid duration." in result.output


def test_works_as_argument():
    @click.command()
    @click.argument("gap", type=click.DURATION)
    def cli(gap):
        click.echo(f"{gap.days}:{gap.seconds}")

    result = CliRunner().invoke(cli, ["2h"])
    assert result.exit_code == 0
    assert result.output.strip() == "0:7200"


def test_works_with_multiple():
    @click.command()
    @click.option("--w", type=click.DURATION, multiple=True)
    def cli(w):
        click.echo(",".join(str(int(x.total_seconds())) for x in w))

    result = CliRunner().invoke(cli, ["--w=1m", "--w=2h"])
    assert result.exit_code == 0
    assert result.output.strip() == "60,7200"


def test_works_in_a_tuple_type():
    @click.command()
    @click.option("--pair", type=(str, click.DURATION))
    def cli(pair):
        click.echo(f"{pair[0]}:{int(pair[1].total_seconds())}")

    result = CliRunner().invoke(cli, ["--pair", "nap", "20m"])
    assert result.exit_code == 0
    assert result.output.strip() == "nap:1200"


def test_help_shows_duration_metavar():
    result = CliRunner().invoke(make_cli(), ["--help"])
    assert result.exit_code == 0
    assert "--wait DURATION" in result.output


def test_convert_without_context_or_param():
    assert click.DURATION.convert("2m", None, None) == timedelta(minutes=2)
    assert click.DURATION(None) is None


def test_timedelta_instance_passes_through_unchanged():
    value = timedelta(hours=1)
    assert click.DURATION.convert(value, None, None) is value


def test_to_info_dict():
    assert click.DURATION.to_info_dict() == {"param_type": "Duration", "name": "duration"}


def test_repr():
    assert repr(click.DURATION) == "DURATION"
