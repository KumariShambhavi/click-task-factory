# Pipeline report: min_count and max_count limits for multiple options

- Generated: 2026-11-28T17:31:12
- Base commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
- Feature tests: 40 (all fail without the solution, all pass with it)
- Regression tests: 2434 (all pass in both runs)
- Harbor nop reward: 0.0
- Harbor oracle reward: 1.0
- Mutation testing: 13 of 13 mutants killed
- Test lists identical to the hand-built task: n/a (no hand-built copy)

## Mutants

- KILLED   1 too-few check off by one (by feature tests) -> 6 failed, 34 passed in 0.16s
- KILLED   2 too-many check off by one (by feature tests) -> 7 failed, 33 passed in 0.27s
- KILLED   3 singular wording lost (by feature tests) -> 1 failed, 39 passed in 0.15s
- KILLED   4 message wording changed (by feature tests) -> 8 failed, 32 passed in 0.16s
- KILLED   5 options without values are checked (by feature tests) -> 1 failed, 39 passed in 0.13s
- KILLED   6 limits without multiple allowed (by feature tests) -> 2 failed, 38 passed in 0.14s
- KILLED   7 booleans accepted as limits (by feature tests) -> 1 failed, 39 passed in 0.14s
- KILLED   8 negative limits allowed (by feature tests) -> 2 failed, 38 passed in 0.14s
- KILLED   9 min above max allowed (by feature tests) -> 1 failed, 39 passed in 0.13s
- KILLED   10 min_count not stored (by feature tests) -> 18 failed, 22 passed in 0.20s
- KILLED   11 max_count not stored (by feature tests) -> 19 failed, 21 passed in 0.21s
- KILLED   12 nargs occurrences flattened (by feature tests) -> 1 failed, 39 passed in 0.15s
- KILLED   13 top-level import added (by click's own regression test) -> 1 failed in 0.10s
- 13 of 13 mutants killed
