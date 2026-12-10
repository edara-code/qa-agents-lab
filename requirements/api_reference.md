# Home Speaker weather skill: API reference

All endpoints return JSON. Errors return `{"error": "<message>"}` with the status code given in the requirements.

## GET /weather/current

Query parameters: `city` (required), `units` (`celsius` or `fahrenheit`, default `celsius`).

```json
{"city": "San Francisco", "region": "California", "country": "US",
 "temperature": 16, "units": "celsius", "conditions": "Fog", "source": "Open-Meteo (CC BY 4.0)"}
```

## GET /weather/forecast

Query parameters: `city` (required), `day` (`today`, `tomorrow`, or a number of days ahead; default `today`), `units` (default `celsius`).

```json
{"city": "San Francisco", "region": "California", "country": "US", "date": "2026-07-14",
 "high": 19, "low": 13, "units": "celsius", "conditions": "Fog",
 "rain_chance": 10, "rain_mm": 0.0, "source": "Open-Meteo (CC BY 4.0)"}
```

`date` is the local date of the forecast day (YYYY-MM-DD). `rain_chance` is the day's maximum chance of rain in percent; `rain_mm` is the day's expected rain in millimetres.

## GET /weather/umbrella

Query parameters: `city` (required), `day` (default `today`).

```json
{"city": "San Francisco", "region": "California", "country": "US", "date": "2026-07-17",
 "umbrella": true, "reason": "70% chance of rain", "source": "Open-Meteo (CC BY 4.0)"}
```

`reason` is one of:
- `"<chance>% chance of rain"` when the umbrella is needed because of the chance of rain
- `"<mm> mm of rain expected"` when it is needed only because of the expected rain
- `"<chance>% chance of rain, <mm> mm expected"` when no umbrella is needed

## POST /ask

Body: `{"text": "<question>"}`. Understands questions that contain `in <city>` at the end, optionally followed by `today`, `tomorrow` or `in <N> days`, and optionally `in fahrenheit`.

- Questions with the word `umbrella` give umbrella advice.
- Questions with a day give a forecast; questions without a day give the current weather.

The response contains `answer` (a sentence), `intent` (`umbrella`, `forecast` or `current`) and the same fields as the matching endpoint. Answer formats:

| Intent | Answer |
|---|---|
| umbrella, needed | `Yes, take an umbrella in <city> <when>: <reason>.` |
| umbrella, not needed | `No umbrella needed in <city> <when>: <reason>.` |
| forecast | `<When> in <city>: <conditions>, high <high>°C, low <low>°C, <rain_chance>% chance of rain.` |
| current | `Right now in <city>: <conditions>, <temperature>°C.` |

`<when>` is `today`, `tomorrow` or `in <N> days` (capitalised at the start of a sentence). With `in fahrenheit`, `°C` becomes `°F`. If no city is found in the question, the response is HTTP 400 with `{"error": "Sorry, I didn't catch which city."}`.

## GET /health

```json
{"status": "ok", "build": "correct", "mode": "recorded"}
```

## Recorded mode (used for testing)

Tests run in recorded mode: the skill reads saved Open-Meteo responses instead of calling the internet, and the clock is fixed at **2026-07-15 04:30 UTC**. The saved data is listed in `test_data.md`. Cities not listed there are unknown (404).

To test R08, send the header `X-Simulate-Upstream: timeout` or `X-Simulate-Upstream: error` with any weather request. The city search still works, and the forecast request then fails in that way. This header works only in recorded mode.
