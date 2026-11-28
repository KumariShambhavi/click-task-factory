from decimal import Decimal

import click
import pytest
from click.testing import CliRunner


def make_option_cli(**option_kwargs):
    @click.command()
    @click.option("--amount", type=click.DECIMAL, **option_kwargs)
    def cli(amount):
        click.echo(f"{type(amount).__name__}:{amount}")

    return cli


def test_decimal_is_exported():
    assert hasattr(click, "DECIMAL")


@pytest.mark.parametrize(
    "text", ["1.10", "0", "-3.14159", "1000000.000001", "1E+2", ".5", "+7"]
)
def test_valid_values_convert_exactly(text):
    result = CliRunner().invoke(make_option_cli(), [f"--amount={text}"])
    assert result.exit_code == 0
    assert result.output.strip() == f"Decimal:{Decimal(text)}"


def test_trailing_zeros_are_kept():
    result = CliRunner().invoke(make_option_cli(), ["--amount=1.10"])
    assert result.output.strip() == "Decimal:1.10"


def test_surrounding_whitespace_is_stripped():
    result = CliRunner().invoke(make_option_cli(), ["--amount= 2.5 "])
    assert result.exit_code == 0
    assert result.output.strip() == "Decimal:2.5"


@pytest.mark.parametrize("default", ["0.00", 5, 0.5, Decimal("9.99")])
def test_defaults_are_converted(default):
    result = CliRunner().invoke(make_option_cli(default=default), [])
    assert result.exit_code == 0
    assert result.output.startswith("Decimal:")


@pytest.mark.parametrize(
    "text",
    ["abc", "", "1,5", "1.2.3", "1e", "NaN", "sNaN", "Infinity", "-Infinity", "inf"],
)
def test_invalid_values_are_rejected_with_a_usage_error(text):
    result = CliRunner().invoke(make_option_cli(), [f"--amount={text}"])
    assert result.exit_code == 2
    assert "is not a valid decimal." in result.output
    assert "Traceback" not in result.output


def test_error_message_quotes_the_value():
    result = CliRunner().invoke(make_option_cli(), ["--amount=abc"])
    assert "Invalid value for '--amount': 'abc' is not a valid decimal." in result.output


def test_works_as_argument():
    @click.command()
    @click.argument("price", type=click.DECIMAL)
    def cli(price):
        click.echo(repr(price))

    result = CliRunner().invoke(cli, ["19.90"])
    assert result.exit_code == 0
    assert result.output.strip() == "Decimal('19.90')"


def test_works_with_multiple():
    @click.command()
    @click.option("--n", type=click.DECIMAL, multiple=True)
    def cli(n):
        click.echo(",".join(str(x) for x in n))

    result = CliRunner().invoke(cli, ["--n=1.0", "--n=2.50"])
    assert result.exit_code == 0
    assert result.output.strip() == "1.0,2.50"


def test_works_in_a_tuple_type():
    @click.command()
    @click.option("--pair", type=(str, click.DECIMAL))
    def cli(pair):
        click.echo(repr(pair))

    result = CliRunner().invoke(cli, ["--pair", "tax", "7.50"])
    assert result.exit_code == 0
    assert result.output.strip() == "('tax', Decimal('7.50'))"


def test_help_shows_decimal_metavar():
    result = CliRunner().invoke(make_option_cli(), ["--help"])
    assert result.exit_code == 0
    assert "--amount DECIMAL" in result.output


def test_convert_without_context_or_param():
    assert click.DECIMAL.convert("1.5", None, None) == Decimal("1.5")
    assert click.DECIMAL(None) is None


def test_decimal_instance_passes_through_unchanged():
    value = Decimal("3.140")
    assert click.DECIMAL.convert(value, None, None) is value


def test_to_info_dict():
    assert click.DECIMAL.to_info_dict() == {"param_type": "Decimal", "name": "decimal"}


def test_repr():
    assert repr(click.DECIMAL) == "DECIMAL"
