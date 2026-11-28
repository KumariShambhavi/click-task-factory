# Add `sort_options` to commands

The `Options` section of a command's `--help` lists the options in the order they were declared. Add a new optional argument, `sort_options`, to `click.Command` that lists them in alphabetical order instead.

## Behavior

- `sort_options` is a keyword argument of `click.Command`. It is therefore accepted by `@click.command(...)`, `@click.group(...)` and `click.Group(...)` as well. It defaults to `False` and is stored on the command as an attribute with the same name, so `command.sort_options` is `False` when not given.
- When `sort_options` is true, the rows of the `Options` section of that command's help are listed in alphabetical order. When it is false, the help output is exactly what it was before this change.
- The sort key of an option is its first declared name with any leading dashes removed, compared ignoring case. An option declared as `"-z", "--alpha"` sorts as `z`, an option declared as `"--Banana"` sorts as `banana`. Options with equal keys keep the order in which they were declared.
- The built-in `--help` option takes part in the sorting like any other option, using its own name.
- Hidden options stay hidden.
- Only the order of the rows in the `Options` section changes. Every row has the same text as without sorting, and every other line of the help output is identical: the usage line, the help text, the `Positional arguments` section, the `Commands` section of a group and the epilog. Arguments are never reordered.
- Sorting affects only how help is displayed. The order in which parameters are processed and in which their callbacks run is not changed, and parsing and parameter values are not changed.
- Each command decides for itself. A subcommand does not inherit `sort_options` from its group, and a group does not inherit it from a subcommand.
- `to_info_dict()` of a command or group returns exactly the same keys and values as before.

## Constraints

- All existing tests must keep passing, including the ones that check the exact contents of an info dict and of help output.
- Importing `click` must stay lightweight. Click's existing test suite restricts which standard-library modules `import click` may load.
- Follow the conventions of the existing code, and document the new argument in the changelog and next to the attribute.
