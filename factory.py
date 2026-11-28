#!/usr/bin/env python3
"""Click task factory.

Turns an authored feature folder (features/<name>/) into a validated task.
Every check runs inside a Docker container built from the pinned base commit,
so the results do not depend on the host Python.

Usage: python3 factory.py check <feature>
"""
import re
import shlex
import subprocess
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FEATURES = ROOT / "features"
REQUIRED = ["feature.toml", "instruction.md", "solution.patch", "test_feature.py", "mutants.json"]

DOCKERFILE = """FROM python:3.12-slim

RUN apt-get update \\
    && apt-get install -y --no-install-recommends git patch less \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN git clone https://github.com/pallets/click.git . \\
    && git checkout {commit}

RUN pip install --no-cache-dir -e . pytest==8.4.1 pytest-json-ctrf==0.3.5
"""


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


NETWORK_ERRORS = ("no such host", "timeout", "timed out", "connection reset",
                  "connection refused", "temporary failure", "tls handshake",
                  "unexpected eof", "network is unreachable")


def sh_retry(cmd, attempts=5, wait=20):
    """Run a command, retrying only when the failure looks like a network problem."""
    for n in range(1, attempts + 1):
        r = sh(cmd)
        text = (r.stderr + r.stdout).lower()
        if r.returncode == 0 or n == attempts or not any(e in text for e in NETWORK_ERRORS):
            return r
        print(f"      network problem (attempt {n}/{attempts}), retrying in {wait}s ...", flush=True)
        time.sleep(wait)


def stage(n, name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    print(f"[{n}] {status}  {name}" + (f"  - {detail}" if detail else ""), flush=True)
    if not ok:
        sys.exit(1)


def in_container(tag, fdir, script):
    return sh(["docker", "run", "--rm", "-e", "PYTHONDONTWRITEBYTECODE=1",
               "-v", f"{fdir}:/feature:ro", tag, "bash", "-c", script])


def counts(text):
    lines = [x for x in text.strip().splitlines() if x.strip()]
    last = lines[-1] if lines else ""
    passed = re.search(r"(\d+) passed", last)
    failed = re.search(r"(\d+) failed", last)
    return (int(passed.group(1)) if passed else 0), (int(failed.group(1)) if failed else 0), last


def check(name):
    fdir = (FEATURES / name).resolve()
    if not fdir.is_dir():
        sys.exit(f"unknown feature: {name}")
    meta = tomllib.loads((fdir / "feature.toml").read_text())
    commit = (ROOT / "BASE_COMMIT.txt").read_text().strip()
    print(f"Feature: {meta['title']}  |  base commit {commit}", flush=True)

    missing = [f for f in REQUIRED if not (fdir / f).is_file()]
    stage(1, "feature folder is complete", not missing and len(commit) == 40,
          f"missing {missing}" if missing else "")

    r = sh(["docker", "version", "--format", "{{.Server.Version}}"])
    stage(2, "Docker is running", r.returncode == 0, r.stdout.strip() or r.stderr.strip()[:200])

    build_dir = ROOT / ".work" / "base-image"
    build_dir.mkdir(parents=True, exist_ok=True)
    (build_dir / "Dockerfile").write_text(DOCKERFILE.format(commit=commit))
    tag = f"click-factory-base:{commit[:12]}"
    print("[3] ...   building the base image (the first run can take several minutes)", flush=True)
    r = sh_retry(["docker", "build", "-t", tag, str(build_dir)])
    stage(3, f"base image built from commit {commit[:12]}", r.returncode == 0,
          tag if r.returncode == 0 else r.stderr[-800:])

    keywords = meta["novelty_keywords"]
    script = ("cd /app; fetched=0; "
              "for i in 1 2 3; do if git fetch -q origin; then fetched=1; break; fi; sleep 3; done; "
              "[ $fetched = 1 ] || exit 3; ")
    for k in keywords:
        q = shlex.quote(k)
        script += (f'echo "{k} $(git grep -n -i -- {q} HEAD -- src docs | wc -l)'
                   f' $(git grep -n -i -- {q} origin/main -- src docs | wc -l)"; ')
    r = in_container(tag, fdir, script)
    hits = {}
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            hits[parts[0]] = (int(parts[1]), int(parts[2]))
    ok = r.returncode == 0 and set(hits) == set(keywords) and all(a == 0 and b == 0 for a, b in hits.values())
    detail = ", ".join(f"{k}: base={a} upstream={b}" for k, (a, b) in hits.items())
    if r.returncode != 0:
        detail = "could not fetch upstream (network?) " + r.stderr[-200:]
    stage(4, "feature is new (absent at the base commit and in upstream main)", ok, detail)

    r = in_container(tag, fdir, "cd /app && git apply --check /feature/solution.patch")
    stage(5, "solution patch applies cleanly to the base commit", r.returncode == 0, r.stderr.strip()[-300:])

    r = in_container(tag, fdir, "cd /feature && pytest test_feature.py -q -p no:cacheprovider 2>&1")
    p0, f0, line = counts(r.stdout)
    stage(6, "feature tests fail without the solution (nop)", r.returncode != 0 and p0 == 0 and f0 > 0, line)

    r = in_container(tag, fdir, "cd /app && git apply /feature/solution.patch && cd /feature "
                                "&& pytest test_feature.py -q -p no:cacheprovider 2>&1")
    p1, f1, line = counts(r.stdout)
    stage(7, "feature tests pass with the solution (oracle)", r.returncode == 0 and f1 == 0 and p1 == f0, line)
    print(f"\nAll checks passed for '{name}': {p1} feature tests fail before the solution and pass after it.")



import datetime
import json
import shutil

TASK_TOML = """schema_version = "1.4"
artifacts = []

[task]
name = "innodata/{task_id}"
version = "1.0.0"
description = "{title}"
authors = []
keywords = ["click", "feature-development"]

[metadata]
base_commit = "{commit}"
repository = "https://github.com/pallets/click"
license = "BSD-3-Clause"

[verifier]
timeout_sec = 600.0
environment_mode = "shared"
collect = []

[verifier.env]

[agent]
timeout_sec = 600.0

[environment]
network_mode = "public"
build_timeout_sec = 1800.0
os = "linux"
mcp_servers = []

[environment.env]

[solution.env]
"""

APPLY_MUTANT = (
    "import json,os,pathlib,sys;m=json.loads(os.environ['MUT']);"
    "p=pathlib.Path(m['file']);s=p.read_text();"
    "sys.exit(97) if m['old'] not in s else p.write_text(s.replace(m['old'],m['new']))"
)


def in_container_env(tag, fdir, script, env):
    cmd = ["docker", "run", "--rm", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{fdir}:/feature:ro"]
    for k, v in env.items():
        cmd += ["-e", f"{k}={v}"]
    return sh(cmd + [tag, "bash", "-c", script])


def harbor_check(tdir, agent, outdir):
    for attempt in range(1, 4):
        shutil.rmtree(outdir, ignore_errors=True)
        r = sh(["harbor", "run", "-p", str(tdir), "-a", agent, "-k", "1", "-o", str(outdir),
                "--no-delete", "-y"])
        found = sorted(Path(outdir).rglob("summary.json"))
        if found:
            return json.loads(found[0].read_text()), r
        if attempt < 3:
            print(f"      Harbor gave no result (attempt {attempt}/3), retrying in 20s ...", flush=True)
            time.sleep(20)
    return None, r


def run_mutants(tag, fdir, mutants):
    lines, survived = [], 0
    for n, m in enumerate(mutants, 1):
        if m.get("target") == "regression":
            tests = "cd /app && pytest -q -p no:cacheprovider tests/test_imports.py 2>&1"
            by = "click's own regression test"
        else:
            tests = "cd /feature && pytest test_feature.py -q -p no:cacheprovider 2>&1"
            by = "feature tests"
        script = 'cd /app && git apply /feature/solution.patch && python3 -c "$APPLY" || exit 97; ' + tests
        r = in_container_env(tag, fdir, script, {"APPLY": APPLY_MUTANT, "MUT": json.dumps(m)})
        last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
        if r.returncode == 97:
            survived += 1
            lines.append(f"INVALID  {n} {m['name']} (could not apply the mutation)")
        elif r.returncode == 0:
            survived += 1
            lines.append(f"SURVIVED {n} {m['name']}  <-- tests did not notice")
        else:
            lines.append(f"KILLED   {n} {m['name']} (by {by}) -> {last}")
    lines.append(f"{len(mutants) - survived} of {len(mutants)} mutants killed")
    return lines, survived


def build(name):
    if shutil.which("harbor") is None:
        sys.exit('harbor was not found on PATH. Install it with: pip install "harbor==0.25.*"')
    check(name)
    fdir = (FEATURES / name).resolve()
    meta = tomllib.loads((fdir / "feature.toml").read_text())
    commit = (ROOT / "BASE_COMMIT.txt").read_text().strip()
    tag = f"click-factory-base:{commit[:12]}"
    task_id = meta["task_id"]

    tdir = ROOT / "generated_tasks" / task_id
    shutil.rmtree(tdir, ignore_errors=True)
    for sub in ("environment", "solution", "tests"):
        (tdir / sub).mkdir(parents=True)
    (tdir / "task.toml").write_text(TASK_TOML.format(task_id=task_id, title=meta["title"], commit=commit))
    (tdir / "instruction.md").write_text((fdir / "instruction.md").read_text())
    (tdir / "environment" / "Dockerfile").write_text(DOCKERFILE.format(commit=commit))
    shutil.copy(fdir / "solution.patch", tdir / "solution" / "solution.patch")
    shutil.copy(ROOT / "templates" / "solve.sh", tdir / "solution" / "solve.sh")
    shutil.copy(fdir / "test_feature.py", tdir / "tests" / "test_feature.py")
    shutil.copy(ROOT / "templates" / "test.sh", tdir / "tests" / "test.sh")
    (tdir / "README.md").write_text(
        f"# innodata/{task_id}\n\n{meta['title']}. Generated by factory.py from features/{name}/.\n")
    for f in (tdir / "solution" / "solve.sh", tdir / "tests" / "test.sh"):
        f.chmod(0o755)

    r = in_container(tag, fdir, "cd /feature && pytest --collect-only -q -p no:cacheprovider test_feature.py 2>&1")
    f2p = [x.strip() for x in r.stdout.splitlines() if x.startswith("test_feature.py::")]
    r = in_container(tag, fdir, "cd /app && pytest -rA -q -p no:cacheprovider 2>&1")
    p2p = [x[len("PASSED "):] for x in r.stdout.splitlines() if x.startswith("PASSED ")]
    _, _, base_line = counts(r.stdout)
    assert len(f2p) == len(set(f2p)) and len(p2p) == len(set(p2p)), "duplicate test ids"
    (tdir / "tests" / "fail_to_pass.json").write_text(json.dumps(f2p, indent=2) + "\n")
    (tdir / "tests" / "pass_to_pass.json").write_text(json.dumps(p2p, indent=2) + "\n")
    stage(8, f"task package assembled in generated_tasks/{task_id}", True)
    stage(9, "regression list recorded inside Docker", len(p2p) > 0 and len(f2p) > 0,
          f"{len(f2p)} feature tests, {len(p2p)} regression tests ({base_line})")

    work = ROOT / ".work" / "runs"
    print("[10] ...  running the Harbor nop check (the first run builds the task image)", flush=True)
    nop, r = harbor_check(tdir, "nop", work / f"{task_id}-nop")
    ok = (bool(nop) and nop["reward"] == 0.0 and nop["feature_tests_passed"] == 0
          and nop["regression_tests_passed"] == nop["regression_tests_total"] == len(p2p))
    stage(10, "Harbor nop check: reward 0.0", ok, json.dumps(nop) if nop else r.stdout[-400:])

    print("[11] ...  running the Harbor oracle check", flush=True)
    orc, r = harbor_check(tdir, "oracle", work / f"{task_id}-oracle")
    ok = (bool(orc) and orc["reward"] == 1.0 and orc["feature_tests_passed"] == orc["feature_tests_total"] == len(f2p)
          and orc["regression_tests_passed"] == orc["regression_tests_total"] == len(p2p))
    stage(11, "Harbor oracle check: reward 1.0", ok, json.dumps(orc) if orc else r.stdout[-400:])

    mutants = json.loads((fdir / "mutants.json").read_text())
    mlines, survived = run_mutants(tag, fdir, mutants)
    ev = ROOT / "evidence" / task_id / "pipeline"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "mutation.txt").write_text("\n".join(mlines) + "\n")
    (ev / "nop-summary.json").write_text(json.dumps(nop, indent=2) + "\n")
    (ev / "oracle-summary.json").write_text(json.dumps(orc, indent=2) + "\n")
    stage(12, "mutation testing: every mutant killed", survived == 0, mlines[-1])

    hb = ROOT / "tasks" / task_id / "tests"
    same = "n/a (no hand-built copy)"
    if (hb / "pass_to_pass.json").is_file() and (hb / "fail_to_pass.json").is_file():
        ok_same = (set(json.loads((hb / "pass_to_pass.json").read_text())) == set(p2p)
                   and set(json.loads((hb / "fail_to_pass.json").read_text())) == set(f2p))
        same = "yes" if ok_same else "NO"
    report = [
        f"# Pipeline report: {meta['title']}",
        "",
        f"- Generated: {datetime.datetime.now().isoformat(timespec='seconds')}",
        f"- Base commit: {commit}",
        f"- Feature tests: {len(f2p)} (all fail without the solution, all pass with it)",
        f"- Regression tests: {len(p2p)} (all pass in both runs)",
        f"- Harbor nop reward: {nop['reward']}",
        f"- Harbor oracle reward: {orc['reward']}",
        f"- Mutation testing: {mlines[-1]}",
        f"- Test lists identical to the hand-built task: {same}",
        "",
        "## Mutants",
        "",
    ] + [f"- {x}" for x in mlines]
    (ev / "report.md").write_text("\n".join(report) + "\n")
    stage(13, f"report written to evidence/{task_id}/pipeline/report.md", True,
          f"test lists identical to the hand-built task: {same}")
    print(f"\nBUILD COMPLETE for '{name}': nop 0.0, oracle 1.0, {mlines[-1]}.")



def build_all():
    names = sorted(d.name for d in FEATURES.iterdir() if (d / "feature.toml").is_file())
    rows, failed = [], 0
    for name in names:
        print(f"\n===== {name} =====", flush=True)
        code = subprocess.run([sys.executable, str(ROOT / "factory.py"), "build", name]).returncode
        meta = tomllib.loads((FEATURES / name / "feature.toml").read_text())
        ev = ROOT / "evidence" / meta["task_id"] / "pipeline"

        def load(fname):
            try:
                return json.loads((ev / fname).read_text())
            except (OSError, ValueError):
                return None

        if code == 0 and load("nop-summary.json") and load("oracle-summary.json"):
            nop, orc = load("nop-summary.json"), load("oracle-summary.json")
            mutants = (ev / "mutation.txt").read_text().strip().splitlines()[-1]
            rows.append(f"| {name} | {meta['task_id']} | {orc['feature_tests_total']} | {nop['reward']} | {orc['reward']} "
                        f"| {orc['regression_tests_passed']}/{orc['regression_tests_total']} | {mutants} | PASS |")
        else:
            failed += 1
            rows.append(f"| {name} | {meta['task_id']} | - | - | - | - | - | FAILED |")
    lines = ["# Build summary", "",
             "| Feature | Task | Feature tests | nop reward | oracle reward | Existing tests passing | Mutation testing | Status |",
             "|---|---|---|---|---|---|---|---|"] + rows
    (ROOT / "evidence").mkdir(exist_ok=True)
    (ROOT / "evidence" / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))
    print(f"\n{len(names) - failed} of {len(names)} features built and validated.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in ("check", "build"):
        (check if sys.argv[1] == "check" else build)(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "build-all":
        build_all()
    else:
        sys.exit("usage: python3 factory.py check|build <feature>  |  python3 factory.py build-all")
