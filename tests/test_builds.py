"""Reference checks for the builds: the correct build meets each requirement, and each planted bug is catchable.

These are not the generated tests. They confirm the answer key: every bug build fails exactly the check
for its own requirement, so a bug that the generated tests miss is a real miss.
"""
import pytest
from fastapi.testclient import TestClient

from weather_skill.app import app
from weather_skill.builds import BUILDS, PLANTED_BUGS

SF = "San Francisco"


def check_r01(c):
    r = c.get("/weather/current", params={"city": "Atlantis"})
    return r.status_code == 404 and r.json() == {"error": "I couldn't find that place."}


def check_r02(c):
    r = c.get("/weather/current", params={"city": "Dublin, CA"}).json()
    return r["region"] == "California" and r["temperature"] == 20


def check_r03(c):
    return c.get("/weather/current", params={"city": SF, "units": "fahrenheit"}).json()["temperature"] == 60


def check_r04(c):
    r = c.get("/weather/forecast", params={"city": "Seattle", "day": "tomorrow"}).json()
    return r["date"] == "2026-07-15" and r["rain_chance"] == 40


def check_r05(c):
    # Tokyo is used because its local date equals the UTC date, so these checks do not depend on R04.
    def umbrella(city, day):
        return c.get("/weather/umbrella", params={"city": city, "day": day}).json()["umbrella"]
    return (umbrella("Tokyo", "3") is True        # exactly 40% chance
            and umbrella("Tokyo", "4") is True    # 10% chance but 1.2 mm
            and umbrella("Tokyo", "0") is False   # 20% chance, 0 mm
            and umbrella("London", "3") is False)  # 25% chance, 0 mm


def check_r06(c):
    r = c.get("/weather/forecast", params={"city": SF, "day": "7"})
    return r.status_code == 400 and r.json() == {"error": "I can only forecast up to 7 days ahead."}


def check_r07(c):
    return c.get("/weather/forecast", params={"city": SF, "day": "3"}).json()["conditions"] == "Rain"


def check_r08(c):
    r = c.get("/weather/current", params={"city": SF}, headers={"X-Simulate-Upstream": "timeout"})
    return r.status_code == 503 and r.json() == {"error": "Weather is unavailable right now."}


def check_r09(c):
    return c.get("/weather/current", params={"city": SF}).json()["source"] == "Open-Meteo (CC BY 4.0)"


CHECKS = {f"R0{i}": globals()[f"check_r0{i}"] for i in range(1, 10)}


@pytest.fixture
def client_for(monkeypatch):
    def make(build):
        monkeypatch.setenv("BUILD", build)
        monkeypatch.setenv("MODE", "recorded")
        monkeypatch.setenv("FLAKE_RATE", "0")
        return TestClient(app)
    return make


@pytest.mark.parametrize("build", BUILDS)
def test_each_build_breaks_only_its_own_requirement(client_for, build):
    c = client_for(build)
    failing = sorted(req for req, check in CHECKS.items() if not check(c))
    expected = [] if build == "correct" else [PLANTED_BUGS[build][0]]
    assert failing == expected
