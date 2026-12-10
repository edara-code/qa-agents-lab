"""Scoring for generated tests: validity, flakiness, requirement coverage, and planted-bug detection.

Definitions (recorded runs, no random timeouts):
- valid test: passes in every run on the correct build
- test bug: fails in every run on the correct build (the test itself is wrong)
- bug caught: a test that is not a test bug fails in every run on the bug's build
Flakiness comes from the flaky runs (random timeouts) and live runs:
- flaky result: a test passes in some runs and fails in others on the same build
"""
import re
from collections import defaultdict

REQ = re.compile(r"test_r(\d{2})", re.IGNORECASE)


def requirement_of(test_name: str) -> str | None:
    m = REQ.search(test_name)
    return f"R{m.group(1)}" if m else None


def outcomes(rows, mode="recorded"):
    """{(build, test): [True if passed, ...]} for one mode. Skipped results are left out."""
    out = defaultdict(list)
    for r in rows:
        if r["mode"] == mode and r["outcome"] != "skipped":
            out[(r["build"], r["test"])].append(r["outcome"] == "passed")
    return out


def classify_tests(rows):
    res = outcomes(rows)
    status = {}
    for (build, test), passes in res.items():
        if build != "correct":
            continue
        if all(passes):
            status[test] = "valid"
        elif not any(passes):
            status[test] = "test bug"
        else:
            status[test] = "flaky"
    return status


def flaky_pairs(rows, mode="flaky"):
    return sorted((b, t) for (b, t), p in outcomes(rows, mode).items() if any(p) and not all(p))


def bug_detection(rows, planted_bugs):
    """{bug_id: [tests that caught it]}"""
    res = outcomes(rows)
    status = classify_tests(rows)
    caught = {}
    for bug in planted_bugs:
        caught[bug] = sorted(t for (b, t), p in res.items()
                             if b == bug and p and not any(p) and status.get(t) != "test bug")
    return caught


def coverage(tests, requirement_ids):
    covered = {requirement_of(t) for t in tests} - {None}
    return {req: req in covered for req in requirement_ids}
