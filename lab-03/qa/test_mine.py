import os
import time

import pytest
import requests

BASE = os.environ.get("QA_BASE_URL", "http://localhost:8080")
PARTNER = os.environ.get("QA_PROFILE", "") == "partner"


def test_ready_says_postgres():
    body = requests.get(f"{BASE}/ready", timeout=5).json()
    assert body["store"] == "postgres"


def test_visits_strictly_increase():
    seen = [requests.get(f"{BASE}/visits", timeout=5).json()["visits"] for _ in range(5)]
    assert all(b > a for a, b in zip(seen, seen[1:]))


def test_visits_rejects_post():
    assert requests.post(f"{BASE}/visits", timeout=5).status_code == 405


@pytest.mark.skipif(PARTNER, reason="only meaningful when the partner is absent")
def test_price_fails_fast_and_readable_without_partner():
    start = time.monotonic()
    r = requests.get(f"{BASE}/price/MK-II", timeout=10)
    elapsed = time.monotonic() - start
    assert r.status_code == 502
    body = r.json()
    assert body["sku"] == "MK-II" and body["error"]
    assert elapsed < 5


@pytest.mark.skipif(not PARTNER, reason="needs the partner stub")
def test_price_currency_from_partner():
    body = requests.get(f"{BASE}/price/MK-II", timeout=10).json()
    assert body["currency"] == "UAH"


@pytest.mark.xfail(strict=True, reason="partner sends price as a string, the API does not convert it")
def test_price_is_a_number():
    body = requests.get(f"{BASE}/price/MK-II", timeout=10).json()
    assert isinstance(body.get("price"), (int, float))