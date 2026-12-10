"""Home Speaker weather skill: a small HTTP API that answers weather questions.

Run it:   uvicorn weather_skill.app:app --app-dir src
Builds:   BUILD=correct (default) or b1..b7 (one planted bug each, see builds.py)
Modes:    MODE=recorded (default, saved data + fixed clock) or MODE=live (real Open-Meteo calls)
"""
import math
import re
from datetime import timedelta

from fastapi import FastAPI, Header, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .builds import current_build, has_bug
from .client import UpstreamError, make_client, mode

SOURCE = "Open-Meteo (CC BY 4.0)"
MAX_DAYS_AHEAD = 6  # today + 6 = 7 days

US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming",
}

ERR_PLACE = "I couldn't find that place."
ERR_DAYS = "I can only forecast up to 7 days ahead."
ERR_DAY = "Day must be today, tomorrow, or a number of days ahead from 0 to 6."
ERR_UNITS = "Units must be celsius or fahrenheit."
ERR_UPSTREAM = "Weather is unavailable right now."
ERR_ASK = "Sorry, I didn't catch which city."


class SkillError(Exception):
    def __init__(self, status: int, message: str):
        self.status, self.message = status, message


# ---------- rules ----------

def round_half_up(x: float) -> int:
    return math.floor(x + 0.5)


def convert(celsius: float, units: str) -> int:
    if units == "fahrenheit":
        f = celsius * 9 / 5 if has_bug("b1") else celsius * 9 / 5 + 32
        return round_half_up(f)
    return round_half_up(celsius)


def describe(code: int) -> str:
    if code == 0:
        return "Clear"
    if code in (1, 2):
        return "Partly cloudy"
    if code == 3:
        return "Cloudy"
    if code in (45, 48):
        return "Fog"
    if code in (51, 53, 55):
        return "Drizzle"
    if code in (61, 63, 65):
        return "Cloudy" if has_bug("b6") else "Rain"
    if code in (71, 73, 75):
        return "Snow"
    if code in (80, 81, 82):
        return "Rain showers"
    if code in (95, 96, 99):
        return "Thunderstorm"
    return "Unknown"


def needs_umbrella(rain_chance: float, rain_mm: float) -> bool:
    chance_rule = rain_chance > 40 if has_bug("b3") else rain_chance >= 40
    return chance_rule or rain_mm >= 1.0


def parse_units(units: str) -> str:
    u = (units or "celsius").strip().lower()
    if u not in ("celsius", "fahrenheit"):
        raise SkillError(400, ERR_UNITS)
    return u


def parse_day(day: str) -> int:
    d = (day or "today").strip().lower()
    if d == "today":
        return 0
    if d == "tomorrow":
        return 1
    if re.fullmatch(r"\d+", d):
        n = int(d)
        limit = 15 if has_bug("b5") else MAX_DAYS_AHEAD
        if n > limit:
            raise SkillError(400, ERR_DAYS)
        return n
    raise SkillError(400, ERR_DAY)


def resolve_place(client, city: str, simulate):
    if not city or not city.strip():
        raise SkillError(404, ERR_PLACE)
    name, _, qualifier = city.partition(",")
    qualifier = qualifier.strip()
    results = client.geocode(name, simulate)
    if qualifier:
        q = qualifier.upper()
        if q in US_STATES:
            if not has_bug("b7"):
                results = [r for r in results if r.get("country_code") == "US" and r.get("admin1") == US_STATES[q]]
        else:
            results = [r for r in results
                       if r.get("country_code", "").upper() == q or r.get("country", "").upper() == q]
    if not results:
        raise SkillError(404, ERR_PLACE)
    return results[0]


def fake_clear_forecast(now):
    """Used only by build b4: pretends the weather is clear when the service fails."""
    days = [(now.date() + timedelta(days=i)).isoformat() for i in range(7)]
    return {"utc_offset_seconds": 0,
            "current": {"temperature_2m": 20.0, "weather_code": 0},
            "daily": {"time": days, "weather_code": [0] * 7, "temperature_2m_max": [20.0] * 7,
                      "temperature_2m_min": [12.0] * 7, "precipitation_probability_max": [0] * 7,
                      "precipitation_sum": [0.0] * 7}}


def get_forecast(client, place, simulate):
    try:
        return client.forecast(place["latitude"], place["longitude"], simulate)
    except UpstreamError:
        if has_bug("b4"):
            return fake_clear_forecast(client.now())
        raise


def day_index(client, data, days_ahead: int):
    now = client.now()
    if has_bug("b2"):
        base = now.date()
    else:
        base = (now + timedelta(seconds=data.get("utc_offset_seconds", 0))).date()
    target = base + timedelta(days=days_ahead)
    dates = data["daily"]["time"]
    if target.isoformat() in dates:
        return dates.index(target.isoformat()), target
    if has_bug("b5") and days_ahead > MAX_DAYS_AHEAD:
        return len(dates) - 1, target
    raise UpstreamError(f"forecast has no data for {target}")


def place_fields(place):
    return {"city": place.get("name"), "region": place.get("admin1"), "country": place.get("country_code")}


# ---------- operations ----------

def op_current(city, units, simulate):
    client = make_client()
    units = parse_units(units)
    try:
        place = resolve_place(client, city, simulate)
        data = get_forecast(client, place, simulate)
        cur = data["current"]
        return {**place_fields(place), "temperature": convert(cur["temperature_2m"], units), "units": units,
                "conditions": describe(cur["weather_code"]), "source": SOURCE}
    except (UpstreamError, KeyError, TypeError):
        raise SkillError(503, ERR_UPSTREAM)


def op_day(city, day, units, simulate):
    client = make_client()
    units = parse_units(units)
    n = parse_day(day)
    try:
        place = resolve_place(client, city, simulate)
        data = get_forecast(client, place, simulate)
        i, target = day_index(client, data, n)
        d = data["daily"]
        return place, {"date": target.isoformat(), "high": convert(d["temperature_2m_max"][i], units),
                       "low": convert(d["temperature_2m_min"][i], units), "units": units,
                       "conditions": describe(d["weather_code"][i]),
                       "rain_chance": d["precipitation_probability_max"][i],
                       "rain_mm": d["precipitation_sum"][i]}
    except (UpstreamError, KeyError, TypeError, IndexError):
        raise SkillError(503, ERR_UPSTREAM)


def op_forecast(city, day, units, simulate):
    place, f = op_day(city, day, units, simulate)
    return {**place_fields(place), **f, "source": SOURCE}


def op_umbrella(city, day, simulate):
    place, f = op_day(city, day, "celsius", simulate)
    yes = needs_umbrella(f["rain_chance"], f["rain_mm"])
    if yes and f["rain_chance"] >= 40:
        reason = f"{f['rain_chance']}% chance of rain"
    elif yes:
        reason = f"{f['rain_mm']} mm of rain expected"
    else:
        reason = f"{f['rain_chance']}% chance of rain, {f['rain_mm']} mm expected"
    return {**place_fields(place), "date": f["date"], "umbrella": yes, "reason": reason, "source": SOURCE}


def when_words(n: int) -> str:
    return {0: "today", 1: "tomorrow"}.get(n, f"in {n} days")


def op_ask(text, simulate):
    t = " " + (text or "").lower().strip().rstrip("?.! ") + " "
    units = "celsius"
    if " in fahrenheit " in t:
        units, t = "fahrenheit", t.replace(" in fahrenheit ", " ")
    if " in celsius " in t:
        t = t.replace(" in celsius ", " ")
    day = None
    m = re.search(r" in (\d+) days? ", t)
    if m:
        day, t = m.group(1), t.replace(m.group(0), " ")
    elif " tomorrow " in t:
        day, t = "tomorrow", t.replace(" tomorrow ", " ")
    elif " today " in t:
        day, t = "today", t.replace(" today ", " ")
    m = re.search(r" in ([a-z][a-z .,'-]*?)\s*$", t)
    if not m:
        raise SkillError(400, ERR_ASK)
    city = m.group(1).strip()
    if "umbrella" in t:
        n = parse_day(day or "today")
        r = op_umbrella(city, day or "today", simulate)
        w = when_words(n)
        answer = (f"Yes, take an umbrella in {r['city']} {w}: {r['reason']}." if r["umbrella"]
                  else f"No umbrella needed in {r['city']} {w}: {r['reason']}.")
        return {"answer": answer, "intent": "umbrella", **r}
    unit = "F" if units == "fahrenheit" else "C"
    if day is None:
        r = op_current(city, units, simulate)
        return {"answer": f"Right now in {r['city']}: {r['conditions']}, {r['temperature']}°{unit}.",
                "intent": "current", **r}
    n = parse_day(day)
    r = op_forecast(city, day, units, simulate)
    w = when_words(n)
    answer = (f"{w[0].upper() + w[1:]} in {r['city']}: {r['conditions']}, high {r['high']}°{unit}, "
              f"low {r['low']}°{unit}, {r['rain_chance']}% chance of rain.")
    return {"answer": answer, "intent": "forecast", **r}


# ---------- HTTP layer ----------

app = FastAPI(title="Home Speaker weather skill")


def respond(fn, *args):
    try:
        return fn(*args)
    except SkillError as e:
        return JSONResponse(status_code=e.status, content={"error": e.message})


def simulate_header(value):
    """X-Simulate-Upstream works only in recorded mode."""
    return value.strip().lower() if (value and mode() == "recorded") else None


class AskBody(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok", "build": current_build(), "mode": mode()}


@app.get("/weather/current")
def weather_current(city: str = Query(""), units: str = Query("celsius"),
                    x_simulate_upstream: str | None = Header(None)):
    return respond(op_current, city, units, simulate_header(x_simulate_upstream))


@app.get("/weather/forecast")
def weather_forecast(city: str = Query(""), day: str = Query("today"), units: str = Query("celsius"),
                     x_simulate_upstream: str | None = Header(None)):
    return respond(op_forecast, city, day, units, simulate_header(x_simulate_upstream))


@app.get("/weather/umbrella")
def weather_umbrella(city: str = Query(""), day: str = Query("today"),
                     x_simulate_upstream: str | None = Header(None)):
    return respond(op_umbrella, city, day, simulate_header(x_simulate_upstream))


@app.post("/ask")
def ask(body: AskBody, x_simulate_upstream: str | None = Header(None)):
    return respond(op_ask, body.text, simulate_header(x_simulate_upstream))
