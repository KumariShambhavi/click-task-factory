# Technical explanation

## Goal
Given a real repository (pallets/click, release 8.5.1), automatically validate and package realistic feature-development tasks for evaluating AI coding systems, in the Harbor 0.25.x task format. Every task starts from the same commit, `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, where all 2,434 existing tests pass.

## Core design decisions

1. **Authoring is separate from validation.** A feature is an authored folder (`instruction.md`, `solution.patch`, `test_feature.py`, `mutants.json`, `feature.toml`). Everything after authoring is automated and uses no model. Validity does not depend on the model being right: a wrong solution or weak tests are caught by the pipeline.
2. **All checks run in Docker, built from the pinned commit.** Results do not depend on the host Python or on a local clone. Stage 3 builds `python:3.12-slim`, clones click and checks out the commit.
3. **The regression list is recorded inside the task's own image.** A regression test is a test that passes at the base commit in the grader's environment. Recording it on the author's machine (Python 3.14) gave 28 false regressions in Docker (see problems below).
4. **The reward follows the specified rule** in `tests/test.sh`: 0.0 if any regression test fails, 1.0 if all feature tests pass, otherwise the share of feature tests passing. Raw logs and a `summary.json` are written to `/logs/verifier`.
5. **Two validation passes, as Harbor defines them.** `nop` must give 0.0 and `oracle` must give 1.0, and the pipeline also runs a cheaper pre-check of the feature tests alone (stages 6 and 7) so failures are found in seconds.
6. **Mutation testing is a pipeline stage.** Each feature ships mutants (small deliberate mistakes). Each mutant is applied to the solution in a fresh container and the tests must fail. Mutants can also target click's own regression test, so the regression list is shown to protect behaviour.
7. **Novelty is checked mechanically.** Stage 4 searches the feature's keywords in the base commit and in upstream `main`; any hit stops the build. This is a keyword check, not a semantic one.

## Task variation strategy
The five tasks differ in what they change and which rules they exercise, not in naming:

| Task | Area of click | Kind of behaviour |
|---|---|---|
| DECIMAL | `types.py` | conversion with exactness and rejection of NaN and infinity |
| DURATION | `types.py` | a small grammar: unit order, no repeats, overflow, ASCII digits |
| min_count / max_count | `core.py`, option validation | counting values from command line, environment, defaults; construction-time errors |
| conflicts_with | `core.py`, parameter processing | a rule between options that must not depend on typing order; which value sources count |
| sort_options | `core.py`, help formatting | display-only change that must not change processing order |

Each instruction states every tested behaviour. Hidden requirements are avoided on purpose: where an existing test constrains the solution (the exact keys of `to_info_dict()`, the allowed-imports test), the instruction says so.

## Problems the pipeline found, and the fixes
1. **Python version mismatch.** The first regression list was recorded on Python 3.14; Docker uses 3.12. Four parametrised test ids differ between versions, and 24 pager tests need the `less` program that the slim image lacks. Result: a false reward of 0.0. Fix: install `less` in the image and record the list inside Docker (stage 9).
2. **Tests that passed without the solution** (task 3, five tests; task 5, one test). They expected a `TypeError`, which click already raises for any unknown argument, or never touched the new argument. Stage 6 caught both. Fix: each such test first proves the new argument is accepted.
3. **A surviving mutant** (task 3): no test showed that an option with an explicit empty default is not checked. Stage 12 caught it. Fix: a new test.
4. **Network drops.** Docker registry lookups failed twice. Fix: stage 3 and the Harbor runs retry on network errors.

## Reused components
- pallets/click 8.5.1 (BSD-3-Clause) as the repository, and its own test suite as the regression suite.
- Harbor 0.25.x (`harbor init` scaffold, `harbor run -a nop` and `-a oracle`).
- Docker, git, pytest 8.4.1, pytest-json-ctrf, Python `tomllib`.

## Models and tools
- **Model:** Claude, free web chat. Used to read the real click source, propose and write the five features, solutions, tests and mutants, and to write the pipeline and documentation. No API key was available, so the pipeline never calls a model.
- **Tools:** WSL2 Ubuntu, Docker Desktop, Harbor 0.25.x, git and the GitHub CLI.
- The authoring rules are in `prompts/author_feature.md`.

## Assumptions and limits
- The verifier runs in the task container (`shared` mode). `separate` mode would isolate the tests from the agent but needs artifact passing; it was not used.
- The image clones click from GitHub, so building needs internet access. The tests themselves need none.
- Features and solutions were written by a model reading the code, then verified automatically. A manual fix is made only when a stage fails, and each such fix is listed above.
- Stage 4 is keyword-based.
- The pipeline needs Python 3.11 or newer.

## Harbor lint
`harbor lint` on the five generated tasks reports a single finding per task, `shared-verifier`, and nothing else (output in `evidence/harbor-lint.txt`). This is deliberate. A shared verifier is Harbor's default, and Harbor's guidance is to use it when the tests need the agent's workspace. These tests import the click source the agent edited; a separate verifier receives only `/logs/artifacts` and configured artifacts, so the modified source would have to be packaged as an artifact.
