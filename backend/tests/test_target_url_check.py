"""Target URL check and Start test (SRS-FR-SET-08, SET-09).

Unit: SDD-UT-SET-22 (result per response), SDD-UT-SET-27 (private hosts refused).
Integration: SDD-IT-SET-08 (POST /api/v1/tests/{id}/start).
No real network: httpx.MockTransport plus a fake DNS resolver.
"""

import asyncio
import ssl

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.test_start import get_checker, get_target_url_lookup
from app.main import app
from app.services.target_url_checker import (
    CheckStatus,
    RefusalReason,
    TargetUrlChecker,
    _DnsError,
)

PUBLIC_IP = "93.184.215.14"


async def public_resolver(host: str) -> list[str]:
    if host == "no-such-host.example":
        raise _DnsError(host)
    if host == "internal.example":
        return ["10.0.0.5"]
    return [PUBLIC_IP]


def checker_for(handler, **kwargs) -> TargetUrlChecker:
    return TargetUrlChecker(
        transport=httpx.MockTransport(handler), resolver=public_resolver, **kwargs
    )


def run(checker: TargetUrlChecker, url: str):
    return asyncio.run(checker.check(url))


def _chained(error: Exception, cause: Exception) -> Exception:
    error.__cause__ = cause
    return error


def status_handler(code: int):
    return lambda request: httpx.Response(code)


# SDD-UT-SET-22
@pytest.mark.parametrize(
    ("code", "status", "reason"),
    [
        (200, CheckStatus.PASSED, None),
        (204, CheckStatus.PASSED, None),
        (404, CheckStatus.WARNING, None),
        (403, CheckStatus.WARNING, None),
        (499, CheckStatus.WARNING, None),
        (500, CheckStatus.REFUSED, RefusalReason.SERVER_ERROR),
        (503, CheckStatus.REFUSED, RefusalReason.SERVER_ERROR),
    ],
)
def test_result_follows_http_status(code, status, reason) -> None:
    result = run(checker_for(status_handler(code)), "https://site.example/page")
    assert (result.status, result.http_status, result.reason) == (status, code, reason)


def test_redirect_is_followed() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/old":
            return httpx.Response(301, headers={"location": "https://site.example/new"})
        return httpx.Response(200)

    result = run(checker_for(handler), "https://site.example/old")
    assert result.status is CheckStatus.PASSED and result.http_status == 200


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (httpx.ConnectTimeout("timed out"), RefusalReason.TIMEOUT),
        (httpx.ReadTimeout("timed out"), RefusalReason.TIMEOUT),
        (httpx.ConnectError("[Errno 111] Connection refused"), RefusalReason.CONNECTION),
        (
            httpx.ConnectError(str(ssl.SSLCertVerificationError("certificate verify failed"))),
            RefusalReason.TLS,
        ),
        (
            _chained(httpx.ConnectError("handshake failed"), ssl.SSLError(1, "bad")),
            RefusalReason.TLS,
        ),
    ],
)
def test_transport_errors_are_refused_with_cause(error, reason) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise error

    result = run(checker_for(handler), "https://site.example/")
    assert result.status is CheckStatus.REFUSED and result.reason is reason


def test_unknown_host_is_refused_as_dns() -> None:
    result = run(checker_for(status_handler(200)), "https://no-such-host.example/")
    assert result.reason is RefusalReason.DNS


@pytest.mark.parametrize("url", ["ftp://site.example/", "not a url", "https:///path"])
def test_invalid_url_is_refused(url) -> None:
    assert run(checker_for(status_handler(200)), url).reason is RefusalReason.INVALID_URL


# SDD-UT-SET-27
@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:8000/",
        "http://127.0.0.1/",
        "http://[::1]/",
        "http://10.1.2.3/",
        "http://192.168.1.10/",
        "http://172.16.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://internal.example/",
        "http://printer.local/",
    ],
)
def test_local_or_private_host_is_refused(url) -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200)

    result = run(checker_for(handler), url)
    assert result.reason is RefusalReason.PRIVATE_HOST
    assert calls == []  # no request is sent to a private host


def test_redirect_to_private_host_is_refused() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "http://169.254.169.254/"})

    result = run(checker_for(handler), "https://site.example/")
    assert result.reason is RefusalReason.PRIVATE_HOST


def test_demo_test_server_host_is_allowed() -> None:
    checker = checker_for(status_handler(200), allowed_hosts=frozenset({"test-server"}))
    assert run(checker, "http://test-server:4000/ok").status is CheckStatus.PASSED


# SDD-IT-SET-08
@pytest.fixture
def client():
    urls = {"t1": "https://site.example/missing", "t2": "http://127.0.0.1/"}

    async def lookup(test_id: str) -> str | None:
        return urls.get(test_id)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404 if request.url.path == "/missing" else 200)

    app.dependency_overrides[get_target_url_lookup] = lambda: lookup
    app.dependency_overrides[get_checker] = lambda: checker_for(handler)
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_start_endpoint_returns_warning_in_camel_case(client) -> None:
    response = client.post("/api/v1/tests/t1/start")
    assert response.status_code == 200
    assert response.json() == {"result": "warning", "httpStatus": 404, "reason": None}


def test_start_endpoint_refuses_private_host(client) -> None:
    body = client.post("/api/v1/tests/t2/start").json()
    assert body["result"] == "refused" and body["reason"] == "private_host"


def test_start_endpoint_unknown_test_is_404(client) -> None:
    assert client.post("/api/v1/tests/nope/start").status_code == 404
