# Pipeline report: click.DECIMAL parameter type

- Generated: 2026-11-28T17:28:42
- Base commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
- Feature tests: 33 (all fail without the solution, all pass with it)
- Regression tests: 2434 (all pass in both runs)
- Harbor nop reward: 0.0
- Harbor oracle reward: 1.0
- Mutation testing: 8 of 8 mutants killed
- Test lists identical to the hand-built task: yes

## Mutants

- KILLED   1 float instead of exact decimal (by feature tests) -> 15 failed, 18 passed in 0.15s
- KILLED   2 NaN and infinity allowed (by feature tests) -> 5 failed, 28 passed in 0.12s
- KILLED   3 wrong exception caught (by feature tests) -> 6 failed, 27 passed in 0.12s
- KILLED   4 error message changed (by feature tests) -> 11 failed, 22 passed in 0.14s
- KILLED   5 Decimal passthrough removed (by feature tests) -> 1 failed, 32 passed in 0.11s
- KILLED   6 wrong type name (by feature tests) -> 2 failed, 31 passed in 0.11s
- KILLED   7 not exported from click (by feature tests) -> 33 failed in 0.30s
- KILLED   8 top-level import added (by click's own regression test) -> 1 failed in 0.10s
- 8 of 8 mutants killed
