from decimal import Decimal, ROUND_HALF_UP
import pytest


def round_half_up(value: float) -> int:
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def c_to_f(celsius: float) -> int:
    f_val = Decimal(str(celsius)) * Decimal("9") / Decimal("5") + Decimal("32")
    return int(f_val.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


SOURCE = "Open-Meteo (CC BY 4.0)"


# --- R01: City resolution and unknown/empty place 404 ---


def test_r01_known_city_resolves(client):
    resp = client.get("/weather/current", params={"city": "San Francisco"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["city"] == "San Francisco"
    assert data["region"] == "California"
    assert data["country"] == "US"


def test_r01_unknown_city_returns_404(client):
    resp = client.get("/weather/current", params={"city": "Atlantis"})
    assert resp.status_code == 404
    assert resp.json() == {"error": "I couldn't find that place."}


def test_r01_empty_city_returns_404(client):
    resp = client.get("/weather/current", params={"city": ""})
    assert resp.status_code == 404
    assert resp.json() == {"error": "I couldn't find that place."}


def test_r01_ask_missing_city_returns_400(client):
    resp = client.post("/ask", json={"text": "What is the weather like right now?"})
    assert resp.status_code == 400
    assert resp.json() == {"error": "Sorry, I didn't catch which city."}


# --- R02: City qualifiers (US state, country code, country name, default first match) ---


def test_r02_default_city_picks_first_result(client):
    resp = client.get("/weather/current", params={"city": "Dublin"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["city"] == "Dublin"
    assert data["region"] == "Leinster"
    assert data["country"] == "IE"
    assert data["temperature"] == 14  # 13.6 -> 14


def test_r02_us_state_abbreviation_qualifier(client):
    resp = client.get("/weather/current", params={"city": "Dublin, CA"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["city"] == "Dublin"
    assert data["region"] == "California"
    assert data["country"] == "US"
    assert data["temperature"] == 20


def test_r02_country_code_qualifier(client):
    resp = client.get("/weather/current", params={"city": "Dublin, IE"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["city"] == "Dublin"
    assert data["region"] == "Leinster"
    assert data["country"] == "IE"


def test_r02_country_name_qualifier(client):
    resp = client.get("/weather/current", params={"city": "Dublin, Ireland"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["city"] == "Dublin"
    assert data["region"] == "Leinster"
    assert data["country"] == "IE"


def test_r02_unmatched_qualifier_returns_404(client):
    resp = client.get("/weather/current", params={"city": "Dublin, TX"})
    assert resp.status_code == 404
    assert resp.json() == {"error": "I couldn't find that place."}


# --- R03: Units and half-up rounding ---


def test_r03_default_celsius_and_half_up_rounding(client):
    # San Francisco current is 15.5 C -> 16
    resp = client.get("/weather/current", params={"city": "San Francisco"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["units"] == "celsius"
    assert data["temperature"] == 16


def test_r03_fahrenheit_conversion_and_rounding(client):
    # Dublin, CA current is 20.0 C -> 68 F; Phoenix is 37.5 C -> 99.5 -> 100 F
    resp = client.get("/weather/current", params={"city": "Phoenix", "units": "fahrenheit"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["units"] == "fahrenheit"
    assert data["temperature"] == c_to_f(37.5)
    assert data["temperature"] == 100


def test_r03_forecast_high_low_half_up_rounding(client):
    # Dublin, CA day 1 (2026-07-15): Max 35.5 C -> 36, Min 17.2 C -> 17
    resp = client.get("/weather/forecast", params={"city": "Dublin, CA", "day": "1"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["high"] == 36
    assert data["low"] == 17


def test_r03_invalid_units_returns_400(client):
    resp = client.get("/weather/current", params={"city": "San Francisco", "units": "kelvin"})
    assert resp.status_code == 400
    assert resp.json() == {"error": "Units must be celsius or fahrenheit."}


# --- R04: Local time zones and relative dates ---


def test_r04_today_uses_city_local_date_west_coast(client):
    # Clock is 2026-07-15 04:30 UTC; SF (UTC-7) local time is 2026-07-14 21:30
    resp = client.get("/weather/forecast", params={"city": "San Francisco", "day": "today"})
    assert resp.status_code == 200
    assert resp.json()["date"] == "2026-07-14"


def test_r04_today_uses_city_local_date_europe_and_japan(client):
    # Dublin IE (UTC+1) local date is 2026-07-15; Tokyo (UTC+9) local date is 2026-07-15
    resp_ie = client.get("/weather/forecast", params={"city": "Dublin, IE", "day": "today"})
    assert resp_ie.status_code == 200
    assert resp_ie.json()["date"] == "2026-07-15"

    resp_jp = client.get("/weather/forecast", params={"city": "Tokyo", "day": "today"})
    assert resp_jp.status_code == 200
    assert resp_jp.json()["date"] == "2026-07-15"


def test_r04_tomorrow_and_n_days_ahead_in_local_tz(client):
    # SF today is 2026-07-14 -> tomorrow is 2026-07-15, 3 days ahead is 2026-07-17
    resp_tmw = client.get("/weather/forecast", params={"city": "San Francisco", "day": "tomorrow"})
    assert resp_tmw.status_code == 200
    assert resp_tmw.json()["date"] == "2026-07-15"

    resp_3d = client.get("/weather/forecast", params={"city": "San Francisco", "day": "3"})
    assert resp_3d.status_code == 200
    assert resp_3d.json()["date"] == "2026-07-17"


# --- R05: Umbrella rules and reason formatting ---


def test_r05_umbrella_not_needed_below_thresholds(client):
    # Seattle today (2026-07-14): 39% chance (<40%), 0.0 mm (<1.0)
    resp = client.get("/weather/umbrella", params={"city": "Seattle", "day": "today"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["umbrella"] is False
    assert data["reason"] == "39% chance of rain, 0.0 mm expected"


def test_r05_umbrella_needed_at_exact_40_percent_chance(client):
    # Seattle day 1 (2026-07-15): 40% chance (>=40%), 0.4 mm (<1.0)
    resp = client.get("/weather/umbrella", params={"city": "Seattle", "day": "1"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["umbrella"] is True
    assert data["reason"] == "40% chance of rain"


def test_r05_umbrella_needed_only_for_rain_mm_at_or_above_1mm(client):
    # Phoenix day 3 (2026-07-17): 35% chance (<40%), 3.0 mm (>=1.0)
    resp = client.get("/weather/umbrella", params={"city": "Phoenix", "day": "3"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["umbrella"] is True
    assert data["reason"] == "3.0 mm of rain expected"


def test_r05_umbrella_needed_for_both_chance_and_mm(client):
    # San Francisco day 3 (2026-07-17): 70% chance, 3.2 mm
    resp = client.get("/weather/umbrella", params={"city": "San Francisco", "day": "3"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["umbrella"] is True
    assert data["reason"] == "70% chance of rain"


# --- R06: Forecast day range 0..6 and day validation errors ---


def test_r06_day_6_max_allowed_forecast_day(client):
    # SF day 6 -> 2026-07-20
    resp = client.get("/weather/forecast", params={"city": "San Francisco", "day": "6"})
    assert resp.status_code == 200
    assert resp.json()["date"] == "2026-07-20"


def test_r06_day_7_or_above_returns_400(client):
    resp = client.get("/weather/forecast", params={"city": "San Francisco", "day": "7"})
    assert resp.status_code == 400
    assert resp.json() == {"error": "I can only forecast up to 7 days ahead."}


def test_r06_negative_day_returns_400(client):
    resp = client.get("/weather/forecast", params={"city": "San Francisco", "day": "-1"})
    assert resp.status_code == 400
    assert resp.json() == {"error": "Day must be today, tomorrow, or a number of days ahead from 0 to 6."}


def test_r06_invalid_day_string_returns_400(client):
    resp = client.get("/weather/forecast", params={"city": "San Francisco", "day": "yesterday"})
    assert resp.status_code == 400
    assert resp.json() == {"error": "Day must be today, tomorrow, or a number of days ahead from 0 to 6."}


# --- R07: Weather code descriptions ---


def test_r07_weather_code_descriptions_across_cities(client):
    # Dublin, CA current: code 0 -> Clear
    r0 = client.get("/weather/current", params={"city": "Dublin, CA"})
    assert r0.status_code == 200
    assert r0.json()["conditions"] == "Clear"

    # Tokyo current: code 2 -> Partly cloudy
    r2 = client.get("/weather/current", params={"city": "Tokyo"})
    assert r2.status_code == 200
    assert r2.json()["conditions"] == "Partly cloudy"

    # Seattle current: code 3 -> Cloudy
    r3 = client.get("/weather/current", params={"city": "Seattle"})
    assert r3.status_code == 200
    assert r3.json()["conditions"] == "Cloudy"

    # San Francisco current: code 45 -> Fog
    r45 = client.get("/weather/current", params={"city": "San Francisco"})
    assert r45.status_code == 200
    assert r45.json()["conditions"] == "Fog"

    # Seattle day 3 (2026-07-17): code 51 -> Drizzle
    r51 = client.get("/weather/forecast", params={"city": "Seattle", "day": "3"})
    assert r51.status_code == 200
    assert r51.json()["conditions"] == "Drizzle"

    # Dublin, IE current: code 61 -> Rain
    r61 = client.get("/weather/current", params={"city": "Dublin, IE"})
    assert r61.status_code == 200
    assert r61.json()["conditions"] == "Rain"

    # London current: code 63 -> Rain; London day 1 (2026-07-16): code 65 -> Rain
    r65 = client.get("/weather/forecast", params={"city": "London", "day": "1"})
    assert r65.status_code == 200
    assert r65.json()["conditions"] == "Rain"

    # Tokyo day 1 (2026-07-16): code 80 -> Rain showers; Tokyo day 2 (2026-07-17): code 81 -> Rain showers
    r81 = client.get("/weather/forecast", params={"city": "Tokyo", "day": "2"})
    assert r81.status_code == 200
    assert r81.json()["conditions"] == "Rain showers"

    # Phoenix day 3 (2026-07-17): code 95 -> Thunderstorm
    r95 = client.get("/weather/forecast", params={"city": "Phoenix", "day": "3"})
    assert r95.status_code == 200
    assert r95.json()["conditions"] == "Thunderstorm"


# --- R08: Upstream timeout / error / unusable data -> 503 ---


def test_r08_upstream_timeout_returns_503(client):
    resp = client.get(
        "/weather/current",
        params={"city": "San Francisco"},
        headers={"X-Simulate-Upstream": "timeout"},
    )
    assert resp.status_code == 503
    assert resp.json() == {"error": "Weather is unavailable right now."}


def test_r08_upstream_error_returns_503(client):
    resp = client.get(
        "/weather/forecast",
        params={"city": "London", "day": "today"},
        headers={"X-Simulate-Upstream": "error"},
    )
    assert resp.status_code == 503
    assert resp.json() == {"error": "Weather is unavailable right now."}


# --- R09: Attribution source on every successful weather answer ---


def test_r09_source_present_on_current_forecast_umbrella_and_ask(client):
    r_curr = client.get("/weather/current", params={"city": "Tokyo"})
    assert r_curr.status_code == 200
    assert r_curr.json()["source"] == SOURCE

    r_fc = client.get("/weather/forecast", params={"city": "Tokyo", "day": "tomorrow"})
    assert r_fc.status_code == 200
    assert r_fc.json()["source"] == SOURCE

    r_umb = client.get("/weather/umbrella", params={"city": "Tokyo", "day": "tomorrow"})
    assert r_umb.status_code == 200
    assert r_umb.json()["source"] == SOURCE

    r_ask = client.post("/ask", json={"text": "What is the weather in Tokyo today?"})
    assert r_ask.status_code == 200
    assert r_ask.json()["source"] == SOURCE


# --- Additional /ask formatting checks ---


def test_r04_ask_current_and_forecast_answer_format(client):
    resp_curr = client.post("/ask", json={"text": "What is the weather in Tokyo?"})
    assert resp_curr.status_code == 200
    data_curr = resp_curr.json()
    assert data_curr["intent"] == "current"
    assert data_curr["answer"] == "Right now in Tokyo: Partly cloudy, 28°C."

    resp_fc = client.post("/ask", json={"text": "Weather in San Francisco tomorrow in fahrenheit"})
    assert resp_fc.status_code == 200
    data_fc = resp_fc.json()
    assert data_fc["intent"] == "forecast"
    assert data_fc["answer"] == f"Tomorrow in San Francisco: Cloudy, high {c_to_f(19.0)}°F, low {c_to_f(13.0)}°F, 20% chance of rain."


def test_r05_ask_umbrella_needed_and_not_needed_format(client):
    resp_yes = client.post("/ask", json={"text": "Do I need an umbrella in London today?"})
    assert resp_yes.status_code == 200
    assert resp_yes.json()["intent"] == "umbrella"
    assert resp_yes.json()["answer"] == "Yes, take an umbrella in London today: 90% chance of rain."

    resp_no = client.post("/ask", json={"text": "Do I need an umbrella in Phoenix today?"})
    assert resp_no.status_code == 200
    assert resp_no.json()["intent"] == "umbrella"
    assert resp_no.json()["answer"] == "No umbrella needed in Phoenix today: 0% chance of rain, 0.0 mm expected."


# --- Live smoke tests against real Open-Meteo API ---


@pytest.mark.live
def test_r01_live_current_weather_known_city(client):
    resp = client.get("/weather/current", params={"city": "San Francisco"})
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["city"], str) and len(data["city"]) > 0
    assert isinstance(data["temperature"], int)
    assert isinstance(data["conditions"], str) and len(data["conditions"]) > 0


@pytest.mark.live
def test_r03_live_current_weather_fahrenheit(client):
    resp = client.get("/weather/current", params={"city": "London", "units": "fahrenheit"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["units"] == "fahrenheit"
    assert isinstance(data["temperature"], int)


@pytest.mark.live
def test_r04_live_forecast_tomorrow_schema(client):
    resp = client.get("/weather/forecast", params={"city": "Tokyo", "day": "tomorrow"})
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["date"], str) and len(data["date"]) == 10
    assert isinstance(data["high"], int)
    assert isinstance(data["low"], int)
    assert isinstance(data["rain_chance"], (int, float))
    assert isinstance(data["rain_mm"], (int, float))


@pytest.mark.live
def test_r05_live_umbrella_endpoint_schema(client):
    resp = client.get("/weather/umbrella", params={"city": "Seattle", "day": "today"})
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["umbrella"], bool)
    assert isinstance(data["reason"], str) and len(data["reason"]) > 0


@pytest.mark.live
def test_r09_live_ask_source_and_answer(client):
    resp = client.post("/ask", json={"text": "What is the weather in San Francisco today?"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"] in {"current", "forecast", "umbrella"}
    assert isinstance(data["answer"], str) and len(data["answer"]) > 0
    assert data["source"] == SOURCE