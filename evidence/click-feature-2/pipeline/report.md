# Pipeline report: click.DURATION parameter type

- Generated: 2026-11-28T07:49:01
- Base commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
- Feature tests: 41 (all fail without the solution, all pass with it)
- Regression tests: 2434 (all pass in both runs)
- Harbor nop reward: 0.0
- Harbor oracle reward: 1.0
- Mutation testing: 11 of 11 mutants killed
- Test lists identical to the hand-built task: yes

## Mutants

- KILLED   1 empty string accepted (by feature tests) -> 1 failed, 40 passed in 0.15s
- KILLED   2 overflow crashes instead of usage error (by feature tests) -> 1 failed, 40 passed in 0.13s
- KILLED   3 non-ASCII digits accepted (by feature tests) -> 1 failed, 40 passed in 0.14s
- KILLED   4 uppercase units accepted (by feature tests) -> 1 failed, 40 passed in 0.12s
- KILLED   5 units mixed up (by feature tests) -> 14 failed, 27 passed in 0.19s
- KILLED   6 whitespace not stripped (by feature tests) -> 1 failed, 40 passed in 0.12s
- KILLED   7 timedelta passthrough removed (by feature tests) -> 2 failed, 39 passed in 0.15s
- KILLED   8 days and hours swapped (by feature tests) -> 10 failed, 31 passed in 0.15s
- KILLED   9 wrong type name (by feature tests) -> 2 failed, 39 passed in 0.13s
- KILLED   10 not exported from click (by feature tests) -> 41 failed in 0.41s
- KILLED   11 top-level import added (by click's own regression test) -> 1 failed in 0.12s
- 11 of 11 mutants killed
