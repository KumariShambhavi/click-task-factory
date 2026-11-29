# click-task-factory

An automated pipeline that turns a feature idea for [pallets/click](https://github.com/pallets/click) into a validated, Harbor-compatible coding task for evaluating AI coding systems. Track 1 (Coding Task Factory) submission for the Innodata AI Hackathon.

Five tasks, each a different kind of change, were built and validated with one command:

| Task | Feature | Kind of change | Feature tests | Mutants killed |
|---|---|---|---|---|
| click-feature-1 | `click.DECIMAL` parameter type | new type, exact numbers | 33 | 8 / 8 |
| click-feature-2 | `click.DURATION` parameter type (`90m`, `2h30m`) | new type with its own grammar | 41 | 11 / 11 |
| click-feature-3 | `min_count` / `max_count` on `multiple=True` options | validation rule on one option | 40 | 13 / 13 |
| click-feature-4 | `conflicts_with` on options | rule between options, order independent | 30 | 14 / 14 |
| click-feature-5 | `sort_options` on commands | help-output behaviour | 17 | 10 / 10 |

Every task starts from the real click release 8.5.1 (commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, recorded in `BASE_COMMIT.txt` and in each `task.toml` under `base_commit`). All 2,434 existing click tests pass at that commit and keep passing with every solution.

## Requirements

- Docker, running
- Python 3.11 or newer (the pipeline uses `tomllib`)
- Git
- Harbor 0.25.x: `pip install "harbor==0.25.*"`
- Internet access: Docker pulls `python:3.12-slim`, and the task image clones click from GitHub
- No model API key is needed to run the pipeline

## Quick start

```bash
git clone https://github.com/KumariShambhavi/click-task-factory.git
cd click-task-factory
python3 -m venv .venv && source .venv/bin/activate
pip install --retries 10 --timeout 60 "harbor==0.25.*"

python3 factory.py build-all          # all five features, about 20-30 minutes
python3 factory.py build decimal      # one feature
python3 factory.py check decimal      # stages 1-7 only (no Harbor), about 1 minute
```

The first run builds the Docker images and is the slowest. `build-all` writes a results table to `evidence/summary.md`. The generated task packages are written to `generated_tasks/`. Network errors during image builds and Harbor runs are retried automatically.

## What the pipeline does

Input: a folder `features/<name>/` with `feature.toml`, `instruction.md`, `solution.patch`, `test_feature.py` and `mutants.json`. Every check runs inside a container built from the pinned base commit, so results do not depend on the host Python.

| Stage | Check |
|---|---|
| 1 | the feature folder is complete |
| 2 | Docker is running |
| 3 | the base image builds at the pinned commit |
| 4 | the feature is new: its keywords are absent at the base commit and in upstream `main` |
| 5 | `solution.patch` applies cleanly |
| 6 | all feature tests fail without the solution |
| 7 | all feature tests pass with the solution, with the same count |
| 8 | the Harbor task package is assembled in `generated_tasks/<task>/` |
| 9 | the regression list is recorded inside the Docker image |
| 10 | Harbor `nop` run: reward must be 0.0 |
| 11 | Harbor `oracle` run: reward must be 1.0 |
| 12 | mutation testing: every deliberate mistake must be caught |
| 13 | a report is written to `evidence/<task>/pipeline/report.md` |

A failing stage stops that feature and prints which stage failed and why.

## Task package format (Harbor 0.25.x)

```
generated_tasks/click-feature-N/
  instruction.md          the requirement, the only file the evaluated AI sees
  solution/solution.patch reference implementation
  solution/solve.sh       applies the patch (used by the oracle)
  tests/test_feature.py   feature tests
  tests/fail_to_pass.json feature tests that must go from failing to passing
  tests/pass_to_pass.json existing click tests that must keep passing
  tests/test.sh           computes the reward
  environment/Dockerfile  click at the pinned commit
  task.toml               metadata, including base_commit
```

Reward (`tests/test.sh`): 0.0 if any regression test fails; 1.0 if every feature test passes; otherwise the share of feature tests that pass. The verifier runs in the task container (`environment_mode = "shared"`).

## Validation evidence

- `evidence/summary.md`: results table of the last `build-all`
- `evidence/<task>/pipeline/`: nop and oracle summaries, mutation results, report
- `evidence/<task>/`: logs of the first hand-built validation of tasks 1 and 2, including full test logs
- `tools/mutate.py`: the first standalone mutation tool (now built into `factory.py`)

Mutation testing breaks the solution in small ways (off-by-one limits, wrong messages, dropped guards, a top-level import that click's own import test must catch) and requires the tests to fail each time. A surviving mutant means a missing test.

## How the features were authored

The feature ideas, solutions, tests and mutants were written with a language model: the free web version of Claude, used in chat by the author, reading the real click source. No model is called by the pipeline, and no API key was available during development. `prompts/author_feature.md` is the instruction and the rules used for authoring. Everything from stage 1 on is automated.

Problems found by the pipeline itself and fixed by hand are listed in `docs/TECHNICAL.md`.

## Adding a feature

1. Create `features/<name>/` with the five files (see `prompts/author_feature.md`).
2. Apply the solution to a click checkout at the base commit and save `git diff` as `solution.patch`.
3. Run `python3 factory.py build <name>`.

## Limits

- The verifier shares the agent's container (`shared` mode). Harbor's linter prefers `separate`; it was not used to keep tasks simple.
- Building needs internet access, because the image clones click from GitHub.
- The first build of each task image takes several minutes.

## Repository layout

| Path | What it is |
|---|---|
| `factory.py` | the pipeline: `check`, `build`, `build-all` |
| `features/<name>/` | the authored input of each feature: `feature.toml`, `instruction.md`, `solution.patch`, `test_feature.py`, `mutants.json` |
| `templates/` | `test.sh` (reward rule) and `solve.sh` (applies the patch), copied into every task |
| `generated_tasks/` | pipeline output: the five Harbor task packages |
| `evidence/` | validation results: `summary.md`, and `<task>/pipeline/` with nop and oracle summaries, mutation results and a report |
| `tasks/` | the first two tasks, built by hand before the pipeline existed; stage 13 compares the pipeline output with them |
| `tools/` | the first standalone mutation scripts, now built into `factory.py` |
| `prompts/author_feature.md` | the rules used to author a feature folder |
| `docs/TECHNICAL.md` | design decisions, problems found and fixed, models and tools |
| `BASE_COMMIT.txt` | the pinned click commit |

`runs/` and `.work/` are scratch folders created when the pipeline runs and are not committed.

## Running the Harbor checks by hand

After a build, any generated task can be checked directly with Harbor:

```bash
harbor run -p generated_tasks/click-feature-4 -a nop -k 1 -o runs/manual-nop --no-delete -y
harbor run -p generated_tasks/click-feature-4 -a oracle -k 1 -o runs/manual-oracle --no-delete -y
find runs/manual-nop runs/manual-oracle -name reward.txt -exec sh -c 'echo "{}:"; cat "{}"' \;
```

Expected: `nop` writes reward `0.0` and `oracle` writes `1.0`. The folder next to `reward.txt` also holds `summary.json` with the number of feature and regression tests passed.

## What a correct run looks like

- `check <feature>` ends with `All checks passed` and equal numbers of feature tests failing before and passing after the solution.
- `build <feature>` ends with `BUILD COMPLETE` and lists nop 0.0, oracle 1.0 and `N of N mutants killed`.
- `build-all` ends with `5 of 5 features built and validated.` and writes `evidence/summary.md`.
- A failing stage prints `[N] FAIL` followed by the reason.

## Troubleshooting

- `Docker is running` fails: start Docker Desktop (on Windows use WSL2 with Docker's WSL integration enabled for your distro).
- `no such host`, timeouts or connection resets: a network drop. The pipeline retries image builds and Harbor runs; run the same command again if it still fails.
- `harbor was not found on PATH`: activate the virtual environment and run `pip install "harbor==0.25.*"`.
- A `tomllib` error: Python 3.11 or newer is required.
- The first build of a task image takes several minutes and Harbor prints nothing while it works.
