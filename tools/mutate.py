#!/usr/bin/env python3
"""Mutation testing: apply the solution, break it in small ways, and check that
the tests fail each time. Usage: mutate.py <task-id>"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / "innodata-factory"
CLICK = ROOT / "click"
PY = str(ROOT / ".clickenv/bin/python")
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def run(cmd, cwd, check=False):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=check, env=ENV)


def main(task_id):
    task = ROOT / "tasks" / task_id
    mutants = json.loads((task / "mutants.json").read_text())
    run(["git", "checkout", "-q", "--", "."], CLICK, True)
    run(["git", "apply", str(task / "solution/solution.patch")], CLICK, True)
    lines, survived = [], 0
    for number, m in enumerate(mutants, 1):
        path = CLICK / m["file"]
        original = path.read_text()
        if m["old"] not in original:
            lines.append(f"SKIPPED  {number} {m['name']} (text to change not found)")
            survived += 1
            continue
        path.write_text(original.replace(m["old"], m["new"]))
        if m.get("target") == "regression":
            cmd, cwd = [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_imports.py"], CLICK
            by = "click's own regression test"
        else:
            cmd, cwd = [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_feature.py"], task
            by = "feature tests"
        result = run(cmd, cwd)
        path.write_text(original)
        last = (result.stdout.strip().splitlines() or ["(no output)"])[-1]
        if result.returncode == 0:
            survived += 1
            lines.append(f"SURVIVED {number} {m['name']}  <-- tests did not notice")
        else:
            lines.append(f"KILLED   {number} {m['name']} (by {by}) -> {last}")
    run(["git", "checkout", "-q", "--", "."], CLICK, True)
    lines.append(f"{len(mutants) - survived} of {len(mutants)} mutants killed")
    out = ROOT / "evidence" / task_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "mutation.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if survived else 0)


main(sys.argv[1])
