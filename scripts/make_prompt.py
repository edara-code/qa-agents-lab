"""Build the test-generation prompt for Gemini from the requirements, API reference, and test data."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INSTRUCTIONS = """You are a senior QA engineer. Write automated API tests in Python with pytest for the Home Speaker
weather skill described below. You only have the requirements, the API reference, and the recorded test data.

Rules for the test file:
1. Write one pytest file. Use the `client` fixture that is already provided; it is a FastAPI TestClient, so
   call `client.get(...)` and `client.post(...)`. Do not import the app and do not set environment variables.
2. Name every test `test_rNN_<short_description>`, where NN is the requirement it checks (for example
   `test_r05_umbrella_when_rain_chance_high`). Each test checks one requirement.
3. The tests run in recorded mode. Use the recorded test data to work out exact expected values.
4. Cover every requirement, including edge cases and error responses.
5. Also write 3 to 5 smoke tests marked `@pytest.mark.live`, named `test_rNN_live_<description>`. These also run
   against the real Open-Meteo API, where the weather and dates are unknown, so they may only check things
   that are true for any real weather (status code, fields present, value types, units, source).
6. Return only the Python code, in one code block.
"""


def main():
    parts = [INSTRUCTIONS,
             "=" * 60, (ROOT / "requirements" / "requirements.md").read_text(),
             "=" * 60, (ROOT / "requirements" / "api_reference.md").read_text(),
             "=" * 60, (ROOT / "requirements" / "test_data.md").read_text(),
             "=" * 60, "# Provided fixture (tests_generated/conftest.py)\n\n```python\n"
             + (ROOT / "tests_generated" / "conftest.py").read_text() + "```\n"]
    out = ROOT / "prompts" / "generate_tests.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n\n".join(parts))
    print(f"Wrote {out.relative_to(ROOT)} ({len(out.read_text()):,} characters)")


if __name__ == "__main__":
    main()
