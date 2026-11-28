# Add a `click.DURATION` parameter type

Click has parameter types for strings, numbers, booleans and UUIDs, but nothing for lengths of time such as `90m` or `2h30m`. Add a new parameter type, available as `click.DURATION`, that converts command-line values to `datetime.timedelta`.

## Accepted syntax

A duration is written with the units `d` (days), `h` (hours), `m` (minutes) and `s` (seconds), each preceded by a whole number.

- At least one unit is required. Units may be left out, but the ones present must appear in the order `d`, `h`, `m`, `s`, and each unit may appear at most once.
- A number may exceed the normal range of its unit, so `90m` and `48h` are valid. Leading zeros are allowed, so `08h` is valid, and so is `0s`.
- Numbers are written with the ASCII digits 0 to 9 only.
- Valid examples: `90m` is 90 minutes, `2h30m` is 2 hours 30 minutes, `1d12h` is 1 day 12 hours, `45s`, `1d30s`, `0d0h0m0s`.
- Leading and trailing whitespace around the whole value is ignored.

## Behavior

- `click.DURATION` is exported from the top-level `click` package and is used like the other ready-made types, for example `@click.option("--wait", type=click.DURATION)`.
- The converted value is a `datetime.timedelta`. The largest valid value is the largest the `timedelta` type allows, so `999999999d` is valid.
- A value that is already a `datetime.timedelta` is returned unchanged, as the very same object.
- Defaults are converted too. A default given as a string such as `"30m"` or as a `timedelta` produces a `timedelta` value.
- Invalid input is a normal usage error, not a Python traceback. The command exits with code 2 and prints the standard click message, for example `Error: Invalid value for '--wait': '30m2h' is not a valid duration.` Invalid input includes the empty string, a number without a unit (`90`), an unknown unit (`5x`), units in the wrong order (`30m2h`), a repeated unit (`1h1h`), whitespace inside the value (`1 h`, `1h 30m`), a sign (`-5m`, `+5m`), a fractional number (`1.5h`), an uppercase unit (`1H`), a unit with no number (`h`) or a number before nothing (`m5`), any other text, non-ASCII digits, and a value too large for `timedelta` (`1000000000d`).
- It works everywhere other types do: as an option, as an argument, with `multiple=True`, and as one element of a tuple type such as `type=(str, click.DURATION)`.
- It must also work when no context or parameter is available, so `click.DURATION.convert("2m", None, None)` returns `timedelta(minutes=2)`, and calling `click.DURATION(None)` returns `None`.
- In help output the metavar is `DURATION`, for example `--wait DURATION`.
- Its type name is `duration`, `repr(click.DURATION)` is `DURATION`, and `click.DURATION.to_info_dict()` returns `{"param_type": "Duration", "name": "duration"}`.

## Constraints

- Importing `click` must stay lightweight. Click's existing test suite restricts which standard-library modules `import click` may load.
- All existing tests must keep passing.
- Follow the conventions of the existing code, and document the new type in the docs and the changelog.
