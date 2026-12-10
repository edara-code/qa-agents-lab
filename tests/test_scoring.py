"""Known-answer tests for the scoring rules."""
from scoring import bug_detection, classify_tests, coverage, flaky_pairs, requirement_of


def row(build, test, outcome, run, mode="recorded"):
    return {"build": build, "mode": mode, "run": run, "test": test, "outcome": outcome, "message": ""}


ROWS = [row(b, t, o, r) for b, t, outs in [
    ("correct", "test_r03_fahrenheit", ["passed"] * 3),
    ("correct", "test_r05_umbrella_40", ["passed"] * 3),
    ("correct", "test_r07_wrong_expectation", ["failed"] * 3),
    ("correct", "test_r08_outage", ["passed", "failed", "passed"]),
    ("b1", "test_r03_fahrenheit", ["failed"] * 3),
    ("b1", "test_r05_umbrella_40", ["passed"] * 3),
    ("b1", "test_r07_wrong_expectation", ["failed"] * 3),
    ("b1", "test_r08_outage", ["passed"] * 3),
    ("b3", "test_r03_fahrenheit", ["passed"] * 3),
    ("b3", "test_r05_umbrella_40", ["failed", "failed", "passed"]),
    ("b3", "test_r07_wrong_expectation", ["failed"] * 3),
    ("b3", "test_r08_outage", ["passed"] * 3),
] for r, o in enumerate(outs, 1)]


def test_requirement_id_from_name():
    assert requirement_of("test_r05_umbrella_at_40") == "R05"
    assert requirement_of("test_umbrella") is None


def test_classification():
    assert classify_tests(ROWS) == {"test_r03_fahrenheit": "valid", "test_r05_umbrella_40": "valid",
                                    "test_r07_wrong_expectation": "test bug", "test_r08_outage": "flaky"}


def test_bug_needs_consistent_failure_from_a_usable_test():
    caught = bug_detection(ROWS, ["b1", "b3"])
    assert caught["b1"] == ["test_r03_fahrenheit"]  # the test bug that always fails does not count
    assert caught["b3"] == []                         # failed in 2 of 3 runs only: not counted as caught


def test_flaky_pairs_and_coverage():
    assert flaky_pairs(ROWS, mode="recorded") == [("b3", "test_r05_umbrella_40"), ("correct", "test_r08_outage")]
    assert coverage(["test_r03_x", "test_r05_y"], ["R03", "R04", "R05"]) == {"R03": True, "R04": False, "R05": True}
