"""Run the generated tests against every build and save each test result.

Three kinds of run, for every build:
- recorded: saved data, no random timeouts. Used for validity, coverage, and bug detection.
- flaky:    saved data, FLAKE_RATE of weather calls time out at random (an unreliable dependency),
            RUNS times. Used for the failure triage study.
- live:     real Open-Meteo calls, only tests marked @pytest.mark.live. Also used for triage.

Output: results/runs.csv with one row per test per run.
Usage:  python scripts/run_builds.py [--runs 3] [--flake-rate 0.05] [--no-live]
"""
import argparse
import csv
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from weather_skill.builds import BUILDS  # noqa: E402

TESTS = ROOT / "tests_generated"
JUNIT = ROOT / "results" / "junit"
OUT = ROOT / "results" / "runs.csv"


def run_pytest(build, kind, run, flake_rate, marker=None):
    xml = JUNIT / f"{build}_{kind}_r{run}.xml"
    mode = "live" if kind == "live" else "recorded"
    env = {**os.environ, "BUILD": build, "MODE": mode, "FLAKE_RATE": str(flake_rate),
           "FLAKE_SEED": f"{build}-{run}"}
    cmd = [sys.executable, "-m", "pytest", str(TESTS), "-q", "-p", "no:cacheprovider",
           f"--junitxml={xml}", "-o", "junit_family=xunit2"]
    if marker:
        cmd += ["-m", marker]
    subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    return parse_junit(xml, build, kind, run)


def parse_junit(xml, build, mode, run):
    rows = []
    if not xml.exists():
        return rows
    for case in ET.parse(xml).getroot().iter("testcase"):
        outcome, message = "passed", ""
        for tag in ("failure", "error", "skipped"):
            el = case.find(tag)
            if el is not None:
                outcome = {"failure": "failed", "error": "error", "skipped": "skipped"}[tag]
                text = (el.get("message") or el.text or "").strip()
                message = text.splitlines()[0][:300] if text else ""
                break
        rows.append({"build": build, "mode": mode, "run": run, "test": case.get("name"),
                     "outcome": outcome, "message": message})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--flake-rate", type=float, default=0.05)
    ap.add_argument("--no-live", action="store_true")
    args = ap.parse_args()

    if not any(TESTS.glob("test_*.py")):
        sys.exit("No generated tests found in tests_generated/. Save Gemini's file there first.")
    JUNIT.mkdir(parents=True, exist_ok=True)
    rows = []
    for build in BUILDS:
        rows += run_pytest(build, "recorded", 1, 0)
        for run in range(1, args.runs + 1):
            rows += run_pytest(build, "flaky", run, args.flake_rate)
        print(f"{build}: recorded x1, flaky x{args.runs} done")
    if not args.no_live:
        for build in BUILDS:
            rows += run_pytest(build, "live", 1, 0, marker="live")
        print("live runs done")

    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["build", "mode", "run", "test", "outcome", "message"])
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {len(rows)} results to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
