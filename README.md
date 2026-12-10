# QA Agents Lab

This project checks how well an AI can do a tester's job. Gemini reads the requirements for a small app and writes tests for it. The tests are then run on copies of the app that have bugs added on purpose, to count how many bugs the tests find.

The app being tested is a simple weather assistant for a smart speaker. It answers questions like *"Do I need an umbrella in San Francisco tomorrow?"* using free weather data from [Open-Meteo](https://open-meteo.com).

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)
![Tests](https://img.shields.io/badge/reference_checks-passing-2ea44f?style=flat-square)

---

## Results at a glance

| Project | What was evaluated | Headline result |
|---|---|---|
| [1. AI-generated API tests](#project-1-ai-generated-api-tests-weather-skill) | 35 pytest tests written by Gemini from 9 requirements, run on 8 builds of a weather skill (1 correct, 7 with one planted bug each) | **35 of 35 tests valid**, **9 of 9 requirements covered**, **7 of 7 planted bugs caught**; 3 bugs were caught by only one test each |

**The main lesson:** test results are only as trustworthy as the setup that produces them. Bug detection runs use repeatable recorded data with no random failures; flakiness is measured separately, so one cannot be mistaken for the other.

---

## LLMs in test automation

| Stage | How an LLM is used |
|---|---|
| **Test generation** | Writes test cases and test scripts from requirements and API documentation |
| **Test data** | Generates inputs, edge cases, and scenarios |
| **Execution** | Tests run at scale across builds and configurations in CI |
| **Triage** | Separates real regressions from flaky failures, groups duplicates, and drafts bug reports |

An LLM test writer is only useful if its tests are correct and actually find bugs. Planting known bugs (bug seeding, also called mutation testing) gives an exact answer key: every planted bug the tests miss is a bug that would have shipped.

---

## Evaluation approach

Every project follows the same loop:

1. **Specify:** written requirements and an API reference ([requirements/](requirements/))
2. **Plant bugs:** builds that each break exactly one requirement, with reference checks that confirm the answer key ([tests/](tests/))
3. **Generate tests:** the LLM gets only the requirements, API reference, and test data, never the code or the bug list ([prompts/](prompts/))
4. **Run:** every test on every build, in repeatable, flaky, and live runs ([scripts/](scripts/))
5. **Score:** valid tests, requirement coverage, bugs caught, and flakiness, with known-answer unit tests for the scoring ([reports/](reports/))

---

## Project 1: AI-generated API tests (weather skill)

**Goal:** Have Gemini write API tests for a Home Speaker weather skill from its requirements, then measure how many tests are valid, how many requirements they cover, and how many planted bugs they catch.

| | |
|---|---|
| **System under test** | A weather skill API that answers questions such as *"Do I need an umbrella in San Francisco tomorrow?"* using [Open-Meteo](https://open-meteo.com) data ([skill](src/weather_skill/app.py)) |
| **Requirements** | 9 rules: city lookup, state and country qualifiers, units and rounding, local time zones, the umbrella rule, the forecast range, weather descriptions, outages, and attribution ([requirements](requirements/requirements.md), [API reference](requirements/api_reference.md)) |
| **Builds** | 1 correct build and 7 builds that each break one requirement; reference checks confirm each bug build fails only its own requirement ([builds](src/weather_skill/builds.py), [reference checks](tests/test_builds.py)) |
| **Test data** | Recorded Open-Meteo responses with a fixed clock, so runs repeat exactly ([test data](requirements/test_data.md)) |
| **Generated tests** | 35 pytest tests by Gemini, including 5 live smoke tests ([prompt](prompts/generate_tests.txt), [tests](tests_generated/test_weather_skill.py)) |
| **Analysis** | Scripts that run every test on every build and score the results ([runner](scripts/run_builds.py), [scoring](src/scoring.py), [report](reports/test_generation_report.md)) |

**Runs per build:**

| Run | Data | Used for |
|---|---|---|
| Recorded | Saved Open-Meteo responses, fixed clock | Validity, coverage, bug detection |
| Flaky (3 runs) | Saved responses, 5% of weather calls time out at random | Flakiness |
| Live | Real Open-Meteo API, live smoke tests only | Real-world checks |

### Results

| Metric | Result |
|---|---|
| Valid tests (pass on the correct build) | **35 of 35** |
| Requirement coverage | **9 of 9** |
| Planted bugs caught | **7 of 7** |
| Live smoke tests (real Open-Meteo API) | 5 of 5 passed on every build |

| Bug | Requirement | What it breaks | Caught by |
|---|---|---|---|
| b1 | R03 | Fahrenheit conversion leaves out the +32 | 2 tests |
| b2 | R04 | "Tomorrow" uses the UTC date instead of the city's local date | 10 tests |
| b3 | R05 | Umbrella needs more than 40% rain chance, so exactly 40% says no | 1 test |
| b4 | R08 | A weather service outage is answered with "Clear" | 2 tests |
| b5 | R06 | Forecasts beyond 7 days are allowed | 1 test |
| b6 | R07 | Rain codes are described as "Cloudy" | 1 test |
| b7 | R02 | "Dublin, CA" resolves to Dublin, Ireland | 4 tests |

### Findings
- **All 7 planted bugs caught**, including two boundary cases (exactly 40% rain chance, and day 7 of the forecast) that Gemini found in the test data without being told
- **Thin margin on three bugs:** b3, b5, and b6 were each caught by a single test, so removing one test would have let any of them through
- **Cross-requirement catches:** the time zone bug (b2) was caught by 10 tests, including tests written for other requirements
- **Large tests are more exposed to flakiness:** the weather code test checks 10 codes in one test (about 20 calls), so a single timeout fails it; across the flaky runs, 142 results failed, spread over 60 test-and-build pairs
- **Live smoke tests** checked only properties that hold for any real weather, and passed on every build

---

## Limitations

- **Explicit requirements:** the requirements state exact thresholds, and the test data lists the days that hit them, which makes boundary cases easier to find than in most real products.
- **One generation run:** results come from one run of one model; they can differ between runs and model versions.
- **Recorded data:** follows Open-Meteo's response format, with values chosen to exercise each requirement.

---

## How to run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn httpx pytest

python scripts/make_recorded_data.py   # recorded Open-Meteo data and the test data sheet
python -m pytest -q                    # reference checks and scoring unit tests
python scripts/run_builds.py           # run the generated tests on all builds
python scripts/score_tests.py          # write the report

uvicorn weather_skill.app:app --app-dir src            # start the skill (http://127.0.0.1:8000/docs)
BUILD=b3 uvicorn weather_skill.app:app --app-dir src   # a build with a planted bug
MODE=live uvicorn weather_skill.app:app --app-dir src  # real Open-Meteo data
```

## Repository structure

```
requirements/       requirements, API reference, recorded test data
prompts/            test generation prompt
src/weather_skill/  the skill, its builds, and the Open-Meteo client
src/scoring.py      scoring rules
tests_generated/    tests written by Gemini
tests/              reference checks and scoring unit tests
scripts/            data, prompt, run, and score scripts
results/            raw run results
reports/            test generation report
```

## Data and license

Weather data from [Open-Meteo](https://open-meteo.com), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
