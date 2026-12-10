# Generated tests: results

- **Generated tests:** 35
- **Runs per build (8 builds):** 1 recorded run (no random timeouts), 3 flaky runs (5% of weather calls time out at random), 1 live run (live tests only, real Open-Meteo calls)
- Validity, coverage, and bug detection use the recorded runs only.

## Summary

| Metric | Value |
|---|---|
| Valid tests (pass in every run on the correct build) | 35 of 35 (100%) |
| Test bugs (fail in every run on the correct build) | 0 |
| Requirement coverage | 9 of 9 |
| Planted bugs caught | 7 of 7 (100%) |

## Planted bugs

| Bug | Requirement | What it breaks | Caught | Caught by |
|---|---|---|---|---|
| b1 | R03 | Fahrenheit conversion leaves out the +32 | yes | `test_r03_fahrenheit_conversion_and_rounding`, `test_r04_ask_current_and_forecast_answer_format` |
| b2 | R04 | 'Tomorrow' is computed from the UTC date instead of the city's local date | yes | `test_r03_forecast_high_low_half_up_rounding`, `test_r04_ask_current_and_forecast_answer_format`, `test_r04_today_uses_city_local_date_west_coast` (+7 more) |
| b3 | R05 | Umbrella needs a rain chance above 40%, so exactly 40% says no | yes | `test_r05_umbrella_needed_at_exact_40_percent_chance` |
| b4 | R08 | When the weather service fails, the skill answers 'Clear' instead of an error | yes | `test_r08_upstream_error_returns_503`, `test_r08_upstream_timeout_returns_503` |
| b5 | R06 | Forecasts beyond 7 days are allowed and repeat the last available day | yes | `test_r06_day_7_or_above_returns_400` |
| b6 | R07 | Rain codes (61, 63, 65) are described as 'Cloudy' | yes | `test_r07_weather_code_descriptions_across_cities` |
| b7 | R02 | A US state qualifier is ignored, so 'Dublin, CA' resolves to Dublin, Ireland | yes | `test_r02_unmatched_qualifier_returns_404`, `test_r02_us_state_abbreviation_qualifier`, `test_r03_forecast_high_low_half_up_rounding` (+1 more) |

## Requirement coverage

| Requirement | Usable tests |
|---|---|
| R01 | 5 |
| R02 | 5 |
| R03 | 5 |
| R04 | 5 |
| R05 | 6 |
| R06 | 4 |
| R07 | 1 |
| R08 | 2 |
| R09 | 2 |

## Test bugs

None.

## Flaky runs (random timeouts)

Failed results across the flaky runs: 142. Tests with mixed pass and fail results on the same build: 60 test-build pairs. These failures feed the triage study.

| Build | Tests with mixed results |
|---|---|
| correct | 9 |
| b1 | 7 |
| b2 | 4 |
| b3 | 10 |
| b4 | 6 |
| b5 | 9 |
| b6 | 10 |
| b7 | 5 |

## Live mode (real Open-Meteo calls)

| Build | Live tests passed | Failed |
|---|---|---|
| correct | 5 | 0 |
| b1 | 5 | 0 |
| b2 | 5 | 0 |
| b3 | 5 | 0 |
| b4 | 5 | 0 |
| b5 | 5 | 0 |
| b6 | 5 | 0 |
| b7 | 5 | 0 |
