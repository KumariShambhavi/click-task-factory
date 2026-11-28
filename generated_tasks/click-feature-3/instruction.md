# Add `min_count` and `max_count` limits to multiple-value options

Click lets an option be repeated by setting `multiple=True`, but there is no way to say how many times it may be given. Add two new optional arguments, `min_count` and `max_count`, to `click.Option` and therefore to the `click.option` decorator, that limit how many values such an option may end up with.

## Behavior

- Both arguments default to `None`, meaning no limit. Each is stored on the option as an attribute with the same name, so `option.min_count` and `option.max_count` are `None` when not given.
- The limits apply to the number of values the option ends up with after parsing. Values may come from the command line, from an environment variable, or from the option's default, and the limits apply to the final value. A value given on the command line replaces the default before the count is taken. With `nargs` greater than 1, each occurrence of the option counts as one value. The count is taken on the converted value, so `type=int` or any other type does not change it.
- Both limits are inclusive. With `min_count=2` exactly two values are accepted, and with `max_count=3` exactly three are accepted. `0` is a valid limit. Setting both to the same number is valid.
- An option that ends up with no values at all is not checked. So `min_count=2` does not make an option mandatory. `required=True` keeps deciding that, and it behaves exactly as before.
- Too few values is a normal usage error: the command exits with code 2 and prints the standard click message for an invalid option value, for example `Error: Invalid value for '--tag': Expected at least 2 values, got 1.`
- Too many values is also a usage error with exit code 2, for example `Error: Invalid value for '--tag': Expected at most 3 values, got 4.`
- The word is singular only when the limit in the message is exactly 1, as in `Expected at most 1 value, got 2.`. Otherwise it is plural, including for a limit of 0: `Expected at most 0 values, got 1.`
- The check happens before the option's callback runs. When the limits are violated the callback is not called. When they are respected the callback receives the same tuple of values as it does without limits.
- The arguments are validated when the option is created, in the same way click already rejects other illegal combinations of arguments:
  - `TypeError` if `min_count` or `max_count` is given without `multiple=True`.
  - `TypeError` if a limit is not an integer. Booleans, floats and strings are not accepted.
  - `ValueError` if a limit is negative.
  - `ValueError` if `min_count` is greater than `max_count`.
- Setting limits changes nothing else about the option. `to_info_dict()` returns exactly the same keys and values as for an option without limits, the help output is identical, and a deep copy of the option or of a command keeps the limits and still enforces them.

## Constraints

- All existing tests must keep passing, including the ones that check the exact contents of an option's info dict.
- Importing `click` must stay lightweight. Click's existing test suite restricts which standard-library modules `import click` may load.
- Follow the conventions of the existing code, and document the new arguments in the docstring and the changelog.
