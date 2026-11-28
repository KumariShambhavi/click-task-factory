# Authoring a feature folder (prompt template)

This is the instruction used to author each `features/<name>/` folder with a language model (free Claude in chat for this submission). The pipeline (`factory.py`) takes the folder from there; nothing after this step involves a model.

## Inputs given to the model
- The base commit of pallets/click (see BASE_COMMIT.txt) and the excerpts of the real source the feature touches.
- The existing tests that pin related behaviour (for example the info-dict and import tests).
- The idea in one sentence, already checked against the base commit and upstream main for novelty.

## Output: five files
1. `feature.toml`: title, task_id, novelty_keywords.
2. `instruction.md`: the only file the evaluated AI sees. It must state every behaviour the tests check, including error wording, edge cases, and what must not change.
3. `solution.patch`: a `git diff` against the base commit, written from reading the real code.
4. `test_feature.py`: pytest tests that use only public behaviour.
5. `mutants.json`: small deliberate mistakes the tests must catch (`file`, `old`, `new`, optional `target: regression`).

## Rules learned while building the five tasks
- Never add a hidden requirement. If a test needs it, the instruction says it.
- Every feature test must fail on the base commit. A test that passes without the solution (for example one that expects a `TypeError` that click already raises for unknown arguments) is invalid. Start such tests by proving the new argument is accepted.
- Keep `import click` light: standard-library imports that are not in the allowed list of `tests/test_imports.py` must be lazy.
- Do not change what existing tests pin, such as `to_info_dict()` keys.
- Cover how a value can arrive: command line, environment variable, default, default map.
- Every rule in the instruction needs a mutant that breaks it. A surviving mutant means a missing test.
- Do not rely on option processing order unless the instruction states it.

## What the pipeline then verifies without a model
Feature folder complete, feature absent upstream, patch applies, tests fail without the solution and pass with it, regression list recorded in Docker, Harbor nop reward 0.0, Harbor oracle reward 1.0, every mutant killed.
