"""Weather data clients: live Open-Meteo calls, or recorded responses with a fixed clock.

MODE=recorded (default) uses saved responses in recorded/ and a fixed clock, so runs repeat exactly.
MODE=live calls the public Open-Meteo API (https://open-meteo.com, data under CC BY 4.0).
FLAKE_RATE (recorded mode only, default 0) makes that share of upstream calls time out at random,
to simulate an unreliable dependency. FLAKE_SEED makes the random sequence repeatable.
"""
import json
import os
import random
from datetime import datetime, timezone
from pathlib import Path

import httpx

RECORDED_DIR = Path(__file__).parent / "recorded"
RECORDED_NOW = datetime(2026, 7, 15, 4, 30, tzinfo=timezone.utc)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DAILY_FIELDS = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum"
CURRENT_FIELDS = "temperature_2m,weather_code"


class UpstreamError(Exception):
    """The weather service timed out, returned an error, or sent unusable data."""


def mode() -> str:
    return os.environ.get("MODE", "recorded").lower()


class RecordedClient:
    def __init__(self):
        self.geocoding = json.loads((RECORDED_DIR / "geocoding.json").read_text())
        self.forecasts = json.loads((RECORDED_DIR / "forecasts.json").read_text())
        self.flake_rate = float(os.environ.get("FLAKE_RATE", "0"))
        self.rng = random.Random(os.environ.get("FLAKE_SEED", "0"))

    def now(self) -> datetime:
        return RECORDED_NOW

    def _maybe_fail(self, simulate: str | None):
        if simulate == "timeout":
            raise UpstreamError("timeout")
        if simulate == "error":
            raise UpstreamError("HTTP 500 from weather service")
        if self.flake_rate and self.rng.random() < self.flake_rate:
            raise UpstreamError("timeout")

    def geocode(self, name: str, simulate: str | None = None) -> list[dict]:
        self._maybe_fail(None)  # X-Simulate-Upstream affects the forecast request only
        return self.geocoding.get(name.strip().lower(), {}).get("results", [])

    def forecast(self, lat: float, lon: float, simulate: str | None = None) -> dict:
        self._maybe_fail(simulate)
        key = f"{lat:.2f},{lon:.2f}"
        if key not in self.forecasts:
            raise UpstreamError(f"no recorded forecast for {key}")
        return self.forecasts[key]


class LiveClient:
    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _get(self, url: str, params: dict) -> dict:
        try:
            r = httpx.get(url, params=params, timeout=self.timeout)
        except httpx.HTTPError as e:
            raise UpstreamError(type(e).__name__) from e
        if r.status_code != 200:
            raise UpstreamError(f"HTTP {r.status_code} from weather service")
        try:
            return r.json()
        except ValueError as e:
            raise UpstreamError("invalid JSON from weather service") from e

    def geocode(self, name: str, simulate: str | None = None) -> list[dict]:
        data = self._get(GEOCODING_URL, {"name": name.strip(), "count": 10, "language": "en", "format": "json"})
        return data.get("results", [])

    def forecast(self, lat: float, lon: float, simulate: str | None = None) -> dict:
        return self._get(FORECAST_URL, {
            "latitude": lat, "longitude": lon,
            "current": CURRENT_FIELDS, "daily": DAILY_FIELDS,
            "timezone": "auto", "forecast_days": 7,
        })


_clients: dict = {}


def make_client():
    """One client per process and setting, so the flake sequence runs on across requests."""
    key = (mode(), os.environ.get("FLAKE_RATE", "0"), os.environ.get("FLAKE_SEED", "0"))
    if key not in _clients:
        if key[0] == "live":
            _clients[key] = LiveClient()
        elif key[0] == "recorded":
            _clients[key] = RecordedClient()
        else:
            raise ValueError("MODE must be 'recorded' or 'live'")
    return _clients[key]
