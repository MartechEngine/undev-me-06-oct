from datetime import datetime, timedelta, timezone
import os

import pytest

from app.services.ttl_policy import (
    parse_duration,
    provider_ttl_str,
    provider_ttl,
    is_fresh,
    remaining_ttl_seconds,
    iso_utc,
)
from app.services.data_banks import ttl_response_headers


@pytest.fixture(autouse=True)
def ttl_config_path(monkeypatch):
    # Resolve backend/config/ttl.yaml relative to this test file
    here = os.path.dirname(__file__)
    ttl_path = os.path.abspath(os.path.join(here, "..", "config", "ttl.yaml"))
    monkeypatch.setenv("TTL_CONFIG_PATH", ttl_path)
    # Clear any cached module state by reloading provider ttl string once
    yield


def test_parse_duration_units():
    assert parse_duration("24h").total_seconds() == 24 * 3600
    assert parse_duration("5d").total_seconds() == 5 * 24 * 3600
    assert parse_duration("300s").total_seconds() == 300
    assert parse_duration("2m").total_seconds() == 120
    assert parse_duration("1500ms").total_seconds() == 1.5


def test_provider_ttl_from_config():
    # Values from backend/config/ttl.yaml
    assert provider_ttl_str("psi") == "24h"
    assert provider_ttl_str("serp") == "5d"
    # Parsed durations
    assert provider_ttl("psi") == timedelta(hours=24)
    assert provider_ttl("serp") == timedelta(days=5)
    # Unknown provider falls back to default (24h)
    assert provider_ttl("unknown").total_seconds() == 24 * 3600


def test_is_fresh_and_remaining_seconds():
    now = datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    future = now + timedelta(seconds=10)
    past = now - timedelta(seconds=5)

    assert is_fresh(future, now=now) is True
    assert is_fresh(past, now=now) is False

    assert remaining_ttl_seconds(future, now=now) == 10
    assert remaining_ttl_seconds(past, now=now) == 0


def test_iso_utc_formats_timezone():
    naive = datetime(2025, 1, 1, 0, 0, 0)  # naive
    aware = datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert iso_utc(naive).endswith("+00:00")
    assert iso_utc(aware).endswith("+00:00")
    assert iso_utc(aware).startswith("2025-01-01T00:00:00")


def test_ttl_response_headers_deterministic():
    # Given a fixed now and expiry, headers should be stable
    now = datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    ttl_expires_at = now + timedelta(minutes=3, seconds=5)

    headers = ttl_response_headers(ttl_expires_at, source="cache", now=now)
    assert headers["x-cache-source"] == "cache"
    assert headers["x-ttl-expires-at"] == iso_utc(ttl_expires_at)
    assert headers["x-ttl-remaining-seconds"] == str(remaining_ttl_seconds(ttl_expires_at, now=now))

    # When ttl_expires_at is None, only x-cache-source should be present
    headers2 = ttl_response_headers(None, source="miss", now=now)
    assert headers2 == {"x-cache-source": "miss"}
