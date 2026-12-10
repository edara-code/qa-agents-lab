"""Builds of the weather skill.

The correct build follows every requirement. Each other build plants exactly one bug.
The active build comes from the BUILD environment variable (default: correct).
"""
import os

PLANTED_BUGS = {
    "b1": ("R03", "Fahrenheit conversion leaves out the +32"),
    "b2": ("R04", "'Tomorrow' is computed from the UTC date instead of the city's local date"),
    "b3": ("R05", "Umbrella needs a rain chance above 40%, so exactly 40% says no"),
    "b4": ("R08", "When the weather service fails, the skill answers 'Clear' instead of an error"),
    "b5": ("R06", "Forecasts beyond 7 days are allowed and repeat the last available day"),
    "b6": ("R07", "Rain codes (61, 63, 65) are described as 'Cloudy'"),
    "b7": ("R02", "A US state qualifier is ignored, so 'Dublin, CA' resolves to Dublin, Ireland"),
}

BUILDS = ["correct"] + list(PLANTED_BUGS)


def current_build() -> str:
    build = os.environ.get("BUILD", "correct").lower()
    if build not in BUILDS:
        raise ValueError(f"Unknown BUILD '{build}'. Use one of: {', '.join(BUILDS)}")
    return build


def has_bug(bug_id: str) -> bool:
    return current_build() == bug_id
