"""Write the recorded Open-Meteo responses used in recorded mode.

The responses follow Open-Meteo's geocoding and forecast formats. Values are chosen so that each
requirement has a clear case to test, for example a day with exactly 40% chance of rain.
Recorded clock: 2026-07-15 04:30 UTC (still July 14 in San Francisco, already July 15 in Europe and Japan).
San Francisco is the main city. Dublin exists in Ireland, California and Ohio, and Ireland comes first,
so 'Dublin, CA' checks that a US state qualifier is read (requirement R02).
"""
import json
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "src" / "weather_skill" / "recorded"

PLACES = {
    "san_francisco": dict(name="San Francisco", latitude=37.77, longitude=-122.42, country_code="US",
                          country="United States", admin1="California", timezone="America/Los_Angeles",
                          offset=-25200, start=date(2026, 7, 14)),
    "dublin_ie": dict(name="Dublin", latitude=53.33, longitude=-6.25, country_code="IE", country="Ireland",
                      admin1="Leinster", timezone="Europe/Dublin", offset=3600, start=date(2026, 7, 15)),
    "dublin_ca": dict(name="Dublin", latitude=37.70, longitude=-121.94, country_code="US", country="United States",
                      admin1="California", timezone="America/Los_Angeles", offset=-25200, start=date(2026, 7, 14)),
    "dublin_oh": dict(name="Dublin", latitude=40.10, longitude=-83.11, country_code="US", country="United States",
                      admin1="Ohio", timezone="America/New_York", offset=-14400, start=date(2026, 7, 15)),
    "seattle": dict(name="Seattle", latitude=47.61, longitude=-122.33, country_code="US", country="United States",
                    admin1="Washington", timezone="America/Los_Angeles", offset=-25200, start=date(2026, 7, 14)),
    "phoenix": dict(name="Phoenix", latitude=33.45, longitude=-112.07, country_code="US", country="United States",
                    admin1="Arizona", timezone="America/Phoenix", offset=-25200, start=date(2026, 7, 14)),
    "london": dict(name="London", latitude=51.51, longitude=-0.13, country_code="GB", country="United Kingdom",
                   admin1="England", timezone="Europe/London", offset=3600, start=date(2026, 7, 15)),
    "tokyo": dict(name="Tokyo", latitude=35.69, longitude=139.69, country_code="JP", country="Japan",
                  admin1="Tokyo", timezone="Asia/Tokyo", offset=32400, start=date(2026, 7, 15)),
}

# current temperature (C), current code, then 7 days of: code, max, min, rain chance %, rain mm
WEATHER = {
    "san_francisco": (15.5, 45, [45, 3, 2, 61, 63, 0, 1], [18.5, 19.0, 21.0, 17.0, 16.5, 22.0, 20.5],
                      [12.5, 13.0, 13.5, 12.0, 11.5, 13.0, 13.5], [10, 20, 15, 70, 85, 0, 5],
                      [0.0, 0.0, 0.0, 3.2, 6.8, 0.0, 0.0]),
    "dublin_ie": (13.6, 61, [61, 63, 3, 2, 0, 80, 95], [17.4, 16.0, 18.5, 19.0, 21.0, 15.5, 14.0],
                  [11.2, 10.5, 12.0, 12.5, 13.0, 10.0, 9.5], [85, 70, 20, 10, 0, 60, 90],
                  [4.2, 2.8, 0.0, 0.0, 0.0, 1.6, 8.0]),
    "dublin_ca": (20.0, 0, [0, 1, 0, 2, 3, 45, 0], [33.0, 35.5, 31.2, 29.0, 27.4, 24.0, 30.0],
                  [16.0, 17.2, 15.5, 14.8, 14.0, 13.5, 15.0], [0, 0, 5, 5, 10, 15, 0],
                  [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
    "dublin_oh": (22.5, 3, [3, 61, 0, 1, 80, 2, 0], [27.0, 24.5, 28.0, 29.5, 26.0, 27.5, 30.0],
                  [18.0, 17.5, 18.5, 19.0, 18.0, 18.5, 20.0], [25, 65, 5, 10, 50, 20, 0],
                  [0.0, 3.1, 0.0, 0.0, 1.4, 0.0, 0.0]),
    "seattle": (16.5, 3, [3, 61, 2, 51, 80, 0, 63], [22.0, 19.5, 23.0, 20.0, 18.0, 25.0, 17.0],
                [14.0, 13.0, 14.5, 13.5, 12.0, 15.0, 11.5], [39, 40, 15, 30, 55, 0, 75],
                [0.0, 0.4, 0.0, 1.2, 2.0, 0.0, 5.5]),
    "phoenix": (37.5, 0, [0, 0, 1, 95, 0, 0, 2], [43.0, 44.5, 42.0, 38.0, 41.0, 42.5, 43.0],
                [30.0, 31.0, 29.5, 27.0, 29.0, 30.5, 31.0], [0, 0, 10, 35, 5, 0, 0],
                [0.0, 0.0, 0.0, 3.0, 0.0, 0.0, 0.0]),
    "london": (15.0, 63, [63, 65, 61, 3, 2, 1, 0], [20.0, 19.0, 21.0, 23.0, 24.0, 25.0, 26.0],
               [13.0, 12.0, 13.0, 14.0, 15.0, 15.0, 16.0], [90, 95, 65, 25, 10, 5, 0],
               [6.5, 12.0, 2.1, 0.0, 0.0, 0.0, 0.0]),
    "tokyo": (28.4, 2, [2, 80, 81, 3, 80, 1, 95], [31.0, 29.0, 28.0, 30.0, 32.0, 33.0, 30.0],
              [24.0, 23.0, 23.0, 24.0, 25.0, 26.0, 25.0], [20, 60, 70, 40, 10, 10, 80],
              [0.0, 3.5, 6.0, 0.4, 1.2, 0.0, 9.0]),
}

SEARCH = {"san francisco": ["san_francisco"], "dublin": ["dublin_ie", "dublin_ca", "dublin_oh"], "seattle": ["seattle"], "phoenix": ["phoenix"],
          "london": ["london"], "tokyo": ["tokyo"]}


def geo_result(i, key):
    p = PLACES[key]
    return {"id": 1000 + i, "name": p["name"], "latitude": p["latitude"], "longitude": p["longitude"],
            "country_code": p["country_code"], "country": p["country"], "admin1": p["admin1"],
            "timezone": p["timezone"]}


def forecast(key):
    p = PLACES[key]
    cur_t, cur_code, codes, tmax, tmin, chance, mm = WEATHER[key]
    days = [(p["start"] + timedelta(days=i)).isoformat() for i in range(7)]
    local_now = f"{p['start'].isoformat()}T{'21:30' if p['offset'] == -25200 else '00:30' if p['offset'] == -14400 else '05:30' if p['offset'] == 3600 else '13:30'}"
    return {
        "latitude": p["latitude"], "longitude": p["longitude"], "generationtime_ms": 0.1,
        "utc_offset_seconds": p["offset"], "timezone": p["timezone"], "elevation": 10.0,
        "current_units": {"time": "iso8601", "interval": "seconds", "temperature_2m": "°C", "weather_code": "wmo code"},
        "current": {"time": local_now, "interval": 900, "temperature_2m": cur_t, "weather_code": cur_code},
        "daily_units": {"time": "iso8601", "weather_code": "wmo code", "temperature_2m_max": "°C",
                        "temperature_2m_min": "°C", "precipitation_probability_max": "%", "precipitation_sum": "mm"},
        "daily": {"time": days, "weather_code": codes, "temperature_2m_max": tmax, "temperature_2m_min": tmin,
                  "precipitation_probability_max": chance, "precipitation_sum": mm},
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    geocoding = {q: {"results": [geo_result(i, k) for i, k in enumerate(keys)]} for q, keys in SEARCH.items()}
    forecasts = {f"{PLACES[k]['latitude']:.2f},{PLACES[k]['longitude']:.2f}": forecast(k) for k in PLACES}
    (OUT / "geocoding.json").write_text(json.dumps(geocoding, indent=2, ensure_ascii=False))
    (OUT / "forecasts.json").write_text(json.dumps(forecasts, indent=2, ensure_ascii=False))
    print(f"Wrote {len(geocoding)} searches and {len(forecasts)} forecasts to {OUT}")
    write_test_data_doc(geocoding, forecasts)


def write_test_data_doc(geocoding, forecasts):
    """Describe the recorded data in plain tables, for testers (requirements/test_data.md)."""
    lines = ["# Recorded test data", "",
             "In recorded mode the clock is fixed at **2026-07-15 04:30 UTC**. Temperatures below are the raw "
             "Celsius values from the weather service, before rounding or conversion.", "",
             "## City search results", "", "| Search name | Results, in order |", "|---|---|"]
    for q, g in geocoding.items():
        res = "; ".join(f"{r['name']}, {r['admin1']}, {r['country_code']} ({r['country']})" for r in g["results"])
        lines.append(f"| {q} | {res} |")
    lines += ["", "Any other search name returns no results.", ""]
    for key, p in PLACES.items():
        f = forecasts[f"{p['latitude']:.2f},{p['longitude']:.2f}"]
        d, c = f["daily"], f["current"]
        lines += [f"## {p['name']}, {p['admin1']}, {p['country_code']}", "",
                  f"Time zone {p['timezone']} (UTC offset {f['utc_offset_seconds'] // 3600:+d} h). "
                  f"Local time at the recorded clock: {c['time'].replace('T', ' ')}. "
                  f"Current: {c['temperature_2m']} °C, weather code {c['weather_code']}.", "",
                  "| Date | Weather code | Max °C | Min °C | Max rain chance % | Rain mm |", "|---|---|---|---|---|---|"]
        for i, day in enumerate(d["time"]):
            lines.append(f"| {day} | {d['weather_code'][i]} | {d['temperature_2m_max'][i]} | "
                         f"{d['temperature_2m_min'][i]} | {d['precipitation_probability_max'][i]} | "
                         f"{d['precipitation_sum'][i]} |")
        lines.append("")
    doc = Path(__file__).resolve().parents[1] / "requirements" / "test_data.md"
    doc.parent.mkdir(exist_ok=True)
    doc.write_text("\n".join(lines))
    print(f"Wrote {doc}")


if __name__ == "__main__":
    main()
