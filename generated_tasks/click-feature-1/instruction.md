# Add a `click.DECIMAL` parameter type

Click has parameter types for strings, integers, floats, booleans and UUIDs, but nothing for exact decimal numbers such as prices. Add a new parameter type, available as `click.DECIMAL`, that converts command-line values to `decimal.Decimal`.

## Behavior

- `click.DECIMAL` is exported from the top-level `click` package and is used like the other ready-made types, for example `@click.option("--amount", type=click.DECIMAL)`.
- It converts text to a `decimal.Decimal` exactly, never through a float. `"1.10"` becomes `Decimal("1.10")` and keeps its trailing zero. Any text that `decimal.Decimal` accepts as a finite number is valid, including a sign, a leading decimal point (`.5`) and scientific notation (`1E+2`).
- Leading and trailing whitespace around the text is ignored.
- A value that is already a `decimal.Decimal` is returned unchanged, as the very same object.
- Defaults are converted too. A default given as a string, an `int`, a `float` or a `Decimal` all produce a `Decimal` value.
- Invalid input is a normal usage error, not a Python traceback. The command exits with code 2 and prints the standard click message, for example `Error: Invalid value for '--amount': 'abc' is not a valid decimal.` Invalid input includes text that is not a number, an empty string, and the special values NaN (including signalling NaN) and infinity in any spelling, such as `NaN`, `sNaN`, `Infinity`, `-Infinity` and `inf`.
- It works everywhere other types do: as an option, as an argument, with `multiple=True`, and as one element of a tuple type such as `type=(str, click.DECIMAL)`.
- It must also work when no context or parameter is available, so `click.DECIMAL.convert("1.5", None, None)` returns `Decimal("1.5")`, and calling `click.DECIMAL(None)` returns `None`.
- In help output the metavar is `DECIMAL`, for example `--amount DECIMAL`.
- Its type name is `decimal`, `repr(click.DECIMAL)` is `DECIMAL`, and `click.DECIMAL.to_info_dict()` returns `{"param_type": "Decimal", "name": "decimal"}`.

## Constraints

- Importing `click` must stay lightweight. Click's existing test suite restricts which standard-library modules `import click` may load, so `decimal` must not be imported when click is imported.
- All existing tests must keep passing.
- Follow the conventions of the existing code, and document the new type in the docs and the changelog.
