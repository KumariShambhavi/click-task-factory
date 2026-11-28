# Pipeline report: conflicts_with: mutually exclusive options

- Generated: 2026-11-28T12:49:57
- Base commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
- Feature tests: 30 (all fail without the solution, all pass with it)
- Regression tests: 2434 (all pass in both runs)
- Harbor nop reward: 0.0
- Harbor oracle reward: 1.0
- Mutation testing: 14 of 14 mutants killed
- Test lists identical to the hand-built task: n/a (no hand-built copy)

## Mutants

- KILLED   1 resilient-parsing guard removed (by feature tests) -> 1 failed, 29 passed in 0.40s
- KILLED   2 environment variable counts as use (by feature tests) -> 1 failed, 29 passed in 0.15s
- KILLED   3 default counts as use (by feature tests) -> 11 failed, 19 passed in 0.21s
- KILLED   4 option names swapped in the message (by feature tests) -> 9 failed, 21 passed in 0.20s
- KILLED   5 message wording changed (by feature tests) -> 10 failed, 20 passed in 0.20s
- KILLED   6 last name shown instead of the first (by feature tests) -> 1 failed, 29 passed in 0.16s
- KILLED   7 stored as given instead of a tuple (by feature tests) -> 8 failed, 22 passed in 0.20s
- KILLED   8 a single string accepted (by feature tests) -> 1 failed, 29 passed in 0.16s
- KILLED   9 non-string items accepted (by feature tests) -> 2 failed, 28 passed in 0.17s
- KILLED   10 self conflict allowed (by feature tests) -> 2 failed, 28 passed in 0.16s
- KILLED   11 check never runs (by feature tests) -> 12 failed, 18 passed in 0.21s
- KILLED   12 declaration order reversed (by feature tests) -> 1 failed, 29 passed in 0.15s
- KILLED   13 conflicts_with order reversed (by feature tests) -> 1 failed, 29 passed in 0.16s
- KILLED   14 top-level import added (by click's own regression test) -> 1 failed in 0.11s
- 14 of 14 mutants killed
