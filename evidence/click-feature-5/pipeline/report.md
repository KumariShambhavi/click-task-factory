# Pipeline report: sort_options: alphabetical options in help

- Generated: 2026-11-28T17:32:23
- Base commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
- Feature tests: 17 (all fail without the solution, all pass with it)
- Regression tests: 2434 (all pass in both runs)
- Harbor nop reward: 0.0
- Harbor oracle reward: 1.0
- Mutation testing: 10 of 10 mutants killed
- Test lists identical to the hand-built task: n/a (no hand-built copy)

## Mutants

- KILLED   1 sorting never happens (by feature tests) -> 9 failed, 8 passed in 0.13s
- KILLED   2 sorting is case sensitive (by feature tests) -> 3 failed, 14 passed in 0.11s
- KILLED   3 dashes are not stripped (by feature tests) -> 2 failed, 15 passed in 0.11s
- KILLED   4 last declared name used as the key (by feature tests) -> 1 failed, 16 passed in 0.10s
- KILLED   5 parameter name used as the key (by feature tests) -> 7 failed, 10 passed in 0.12s
- KILLED   6 order is reversed (by feature tests) -> 8 failed, 9 passed in 0.14s
- KILLED   7 ties are reversed (by feature tests) -> 2 failed, 15 passed in 0.12s
- KILLED   8 sort_options not stored (by feature tests) -> 10 failed, 7 passed in 0.14s
- KILLED   9 sorting on by default (by feature tests) -> 4 failed, 13 passed in 0.11s
- KILLED   10 top-level import added (by click's own regression test) -> 1 failed in 0.10s
- 10 of 10 mutants killed
