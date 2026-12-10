"""Score the generated tests from results/runs.csv and write reports/test_generation_report.md."""
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from scoring import bug_detection, classify_tests, coverage, flaky_pairs, outcomes, requirement_of  # noqa: E402
from weather_skill.builds import PLANTED_BUGS  # noqa: E402

RUNS = ROOT / "results" / "runs.csv"
REPORT = ROOT / "reports" / "test_generation_report.md"
SUMMARY = ROOT / "results" / "test_summary.csv"
REQUIREMENTS = [f"R0{i}" for i in range(1, 10)]


def table(header, rows):
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + \
           ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def main():
    if not RUNS.exists():
        sys.exit("results/runs.csv not found. Run scripts/run_builds.py first.")
    rows = list(csv.DictReader(open(RUNS)))
    status = classify_tests(rows)
    tests = sorted(status)
    usable = [t for t in tests if status[t] != "test bug"]
    counts = Counter(status.values())
    cov = coverage(usable, REQUIREMENTS)
    caught = bug_detection(rows, PLANTED_BUGS)
    n_caught = sum(1 for b in caught if caught[b])
    flaky = flaky_pairs(rows, "flaky")
    flaky_runs = max((int(r["run"]) for r in rows if r["mode"] == "flaky"), default=0)
    live = outcomes(rows, "live")
    timeouts = sum(1 for r in rows if r["mode"] == "flaky" and r["outcome"] != "passed")

    lines = ["# Generated tests: results", "",
             f"- **Generated tests:** {len(tests)}",
             f"- **Runs per build ({1 + len(PLANTED_BUGS)} builds):** 1 recorded run (no random timeouts), "
             f"{flaky_runs} flaky runs (5% of weather calls time out at random)"
             + (", 1 live run (live tests only, real Open-Meteo calls)" if live else ""),
             "- Validity, coverage, and bug detection use the recorded runs only.", "",
             "## Summary", ""]
    lines += table(["Metric", "Value"], [
        ["Valid tests (pass in every run on the correct build)", f"{counts['valid']} of {len(tests)} ({counts['valid'] / len(tests):.0%})"],
        ["Test bugs (fail in every run on the correct build)", counts["test bug"]],
        ["Requirement coverage", f"{sum(cov.values())} of {len(REQUIREMENTS)}"],
        ["Planted bugs caught", f"{n_caught} of {len(PLANTED_BUGS)} ({n_caught / len(PLANTED_BUGS):.0%})"],
    ])

    lines += ["", "## Planted bugs", ""]
    lines += table(["Bug", "Requirement", "What it breaks", "Caught", "Caught by"], [
        [b, req, desc, "yes" if caught[b] else "**no**", ", ".join(f"`{t}`" for t in caught[b][:3])
         + (f" (+{len(caught[b]) - 3} more)" if len(caught[b]) > 3 else "")]
        for b, (req, desc) in PLANTED_BUGS.items()])

    per_req = Counter(requirement_of(t) for t in usable)
    lines += ["", "## Requirement coverage", ""]
    lines += table(["Requirement", "Usable tests"], [[r, per_req.get(r, 0)] for r in REQUIREMENTS])
    untagged = [t for t in tests if not requirement_of(t)]
    if untagged:
        lines += ["", f"Tests without a requirement ID in their name: {len(untagged)}"]

    bad = [t for t in tests if status[t] == "test bug"]
    lines += ["", "## Test bugs", ""]
    if bad:
        msgs = {r["test"]: r["message"] for r in rows if r["build"] == "correct" and r["mode"] == "recorded"
                and r["outcome"] != "passed"}
        lines += table(["Test", "Failure on the correct build"], [[f"`{t}`", msgs.get(t, "")[:150]] for t in bad])
    else:
        lines.append("None.")

    lines += ["", "## Flaky runs (random timeouts)", "",
              f"Failed results across the flaky runs: {timeouts}. Tests with mixed pass and fail results on the "
              f"same build: {len(flaky)} test-build pairs. These failures feed the triage study.", ""]
    per_build = Counter(b for b, _ in flaky)
    lines += table(["Build", "Tests with mixed results"], [[b, per_build.get(b, 0)] for b in ["correct"] + list(PLANTED_BUGS)])

    if live:
        lines += ["", "## Live mode (real Open-Meteo calls)", ""]
        lines += table(["Build", "Live tests passed", "Failed"], [
            [b, sum(1 for (bb, t), p in live.items() if bb == b and all(p)),
             sum(1 for (bb, t), p in live.items() if bb == b and not all(p))]
            for b in ["correct"] + list(PLANTED_BUGS)])

    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    with open(SUMMARY, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["test", "requirement", "status_on_correct_build", "catches"])
        for t in tests:
            w.writerow([t, requirement_of(t) or "", status[t], " ".join(b for b in caught if t in caught[b])])
    print("\n".join(lines))
    print(f"\nSaved {REPORT.relative_to(ROOT)} and {SUMMARY.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
