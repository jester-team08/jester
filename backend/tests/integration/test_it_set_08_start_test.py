"""SDD-IT-SET-08 Start test endpoint -> TargetUrlChecker -> test web server TS"""

import time

import httpx
import pytest
from it_support import TS_URL, count
from sqlalchemy import text


@pytest.fixture
def ts():
    try:
        httpx.get(TS_URL + "/health", timeout=3)
    except httpx.HTTPError:
        pytest.skip(f"test web server TS not running at {TS_URL}")
    return TS_URL


def _start(api, url: str) -> dict:
    tid = api.create_test(targetUrl=url)["id"]
    r = api.post(f"/tests/{tid}/start")
    assert r.status_code == 200
    return r.json()


@pytest.mark.parametrize(
    ("path", "status", "http", "reason"),
    [
        ("/ok", "passed", 200, "ok"),
        ("/missing", "warning", 404, "client_error"),
        ("/error", "refused", 500, "server_error"),
    ],
)
def test_status_classes(api, db, ts, path, status, http, reason) -> None:
    tests_before = count(db, "SELECT count(*) FROM test")
    assert _start(api, ts + path) == {"status": status, "httpStatus": http, "reasonCode": reason}
    assert count(db, "SELECT count(*) FROM test") == tests_before + 1  # only the new test
    db.rollback()
    assert db.execute(text("SELECT to_regclass('test_execution')")).scalar() is None


def test_host_not_resolved(api) -> None:
    assert _start(api, "https://jester-check.invalid")["reasonCode"] == "dns"


@pytest.mark.slow
def test_slow_is_refused_after_30_seconds(api, ts) -> None:
    started = time.monotonic()
    result = _start(api, ts + "/slow")
    elapsed = time.monotonic() - started
    assert result["status"] == "refused" and result["reasonCode"] == "timeout"
    assert 29 <= elapsed <= 32
