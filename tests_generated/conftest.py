"""Shared setup for the generated tests: a `client` fixture that calls the weather skill in-process."""
import pytest
from fastapi.testclient import TestClient

from weather_skill.app import app


@pytest.fixture
def client():
    return TestClient(app)
