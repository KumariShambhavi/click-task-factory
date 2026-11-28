# Add `conflicts_with` to options

Click has no way to say that two options must not be used together. Add a new optional argument, `conflicts_with`, to `click.Option` and therefore to the `click.option` decorator. Giving an option together with one it conflicts with is a usage error.

## Behavior

- `conflicts_with` is a list or tuple of parameter names, the Python names that appear in the command function (`"csv"` for `--csv`). It defaults to an empty tuple. The option stores it as a tuple in an attribute with the same name, so `option.conflicts_with` is `()` when not given, and a list that was given is stored as a tuple.
- An option counts as *used* only when its value was given on the command line, whatever that value is, so `--no-csv` counts for `--csv/--no-csv`. A value that comes from a default, from an environment variable, from the context's `default_map`, or from a prompt does not count as use.
- If an option that declares `conflicts_with` and an option it names are both used, the command fails before anything runs. It is a normal usage error: exit code 2 and a usage message, with the text `Error: Option '--json' cannot be used together with '--csv'.` The declaring option is named first and the other option second. Each option is shown by the first name in its declaration, so an option declared as `"-j", "--json"` is shown as `-j`.
- The rule is symmetric. It is enough to declare the conflict on one of the two options, and the order in which the user types them does not matter.
- When two options each declare a conflict with the other, the one declared first on the command is reported first. Options are taken in declaration order, top to bottom as they are written in the source. When one option names several conflicting options that were all used, the first of them in the `conflicts_with` sequence is reported.
- An option that is given several times counts as used once, and the error is reported once.
- Names in `conflicts_with` that do not match an option given on the command line have no effect.
- The check applies to the options of each command separately. It works for the options of a group and for the options of a subcommand.
- The check happens after all of the command's parameters have been processed and before the command's function runs. When the rule is broken the function is not called. Eager options such as `--help` still work when conflicting options are also given.
- During resilient parsing, as used by shell completion, the rule is not enforced and nothing fails.
- The argument is validated when the option is created:
  - `TypeError` if `conflicts_with` is not a list or tuple. A single string and `None` are not accepted.
  - `TypeError` if any item is not a string.
  - `ValueError` if the option lists its own name.
- Setting `conflicts_with` changes nothing else about the option. `to_info_dict()` returns exactly the same keys and values as for an option without it, the help output is identical, and a deep copy of a command keeps the conflicts and still enforces them.

## Constraints

- All existing tests must keep passing, including the ones that check the exact contents of an option's info dict.
- Importing `click` must stay lightweight. Click's existing test suite restricts which standard-library modules `import click` may load.
- Follow the conventions of the existing code, and document the new argument in the docstring and the changelog.
