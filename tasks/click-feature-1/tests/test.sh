#!/bin/bash
# Reward: 0.0 if any regression test fails; 1.0 if every feature test passes;
# otherwise the share of feature tests that pass.
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

cd /tests
pytest -rA -q -p no:cacheprovider test_feature.py > /logs/verifier/feature_tests.log 2>&1

cd /app
pytest -rA -q -p no:cacheprovider > /logs/verifier/regression_tests.log 2>&1

python3 - <<'PY'
import json


def passed(path):
    ids = set()
    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith("PASSED "):
                ids.add(line[len("PASSED "):].rstrip("\n"))
    return ids


f2p = json.load(open("/tests/fail_to_pass.json"))
p2p = json.load(open("/tests/pass_to_pass.json"))
feature_passed = passed("/logs/verifier/feature_tests.log")
regression_passed = passed("/logs/verifier/regression_tests.log")

regressions = [t for t in p2p if t not in regression_passed]
features_ok = [t for t in f2p if t in feature_passed]

if regressions:
    reward = 0.0
elif len(features_ok) == len(f2p):
    reward = 1.0
else:
    reward = len(features_ok) / len(f2p)

summary = {
    "reward": reward,
    "feature_tests_passed": len(features_ok),
    "feature_tests_total": len(f2p),
    "regression_tests_passed": len(p2p) - len(regressions),
    "regression_tests_total": len(p2p),
    "regression_failures_sample": regressions[:10],
}
open("/logs/verifier/reward.txt", "w").write(str(reward) + "\n")
json.dump(summary, open("/logs/verifier/summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))
PY
