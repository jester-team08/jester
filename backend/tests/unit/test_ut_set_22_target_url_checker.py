"""SDD-UT-SET-22 TargetUrlChecker.check(url) - FR-SET-08, FR-SET-09 (stub HTTP client)"""

import socket
import ssl

import httpx
import pytest

from app.domain.enums import TargetCheckStatus as S
from app.infra.target_url_checker import HttpTargetUrlChecker


def checker(handler) -> HttpTargetUrlChecker:
    return HttpTargetUrlChecker(
        transport=httpx.MockTransport(handler), resolver=lambda h: ["93.184.216.34"]
    )


@pytest.mark.parametrize("status", [200, 399])
def test_passed(status: int) -> None:
    r = checker(lambda req: httpx.Response(status)).check("https://myapp.com")
    assert r.status == S.passed and r.http_status == status


def test_redirect_then_200() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/old":
            return httpx.Response(301, headers={"Location": "https://myapp.com/new"})
        return httpx.Response(200)

    r = checker(handler).check("https://myapp.com/old")
    assert r.status == S.passed and r.http_status == 200


@pytest.mark.parametrize("status", [400, 404, 499])
def test_warning(status: int) -> None:
    r = checker(lambda req: httpx.Response(status)).check("https://myapp.com")
    assert (r.status, r.http_status, r.reason) == (S.warning, status, "client_error")


@pytest.mark.parametrize("status", [500, 503])
def test_server_error(status: int) -> None:
    r = checker(lambda req: httpx.Response(status)).check("https://myapp.com")
    assert (r.status, r.http_status, r.reason) == (S.refused, status, "server_error")


def test_no_response_within_30_seconds() -> None:
    def handler(req):
        raise httpx.ReadTimeout("no response", request=req)

    r = checker(handler).check("https://myapp.com")
    assert (r.status, r.reason) == (S.refused, "timeout")


def test_host_not_resolved() -> None:
    def resolver(host):
        raise socket.gaierror("Name or service not known")

    c = HttpTargetUrlChecker(
        transport=httpx.MockTransport(lambda r: httpx.Response(200)), resolver=resolver
    )
    assert (c.check("https://jester-check.invalid").reason) == "dns"


def test_connection_fails() -> None:
    def handler(req):
        raise httpx.ConnectError("Connection refused", request=req)

    r = checker(handler).check("https://myapp.com")
    assert (r.status, r.reason) == (S.refused, "connection")


def test_tls_handshake_fails() -> None:
    def handler(req):
        raise httpx.ConnectError(
            "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed", request=req
        )

    r = checker(handler).check("https://myapp.com")
    assert (r.status, r.reason) == (S.refused, "tls")


def test_private_address_refused_unless_trusted() -> None:
    c = HttpTargetUrlChecker(
        transport=httpx.MockTransport(lambda r: httpx.Response(200)),
        resolver=lambda h: ["10.0.0.5"],
    )
    assert c.check("http://intranet.example.com").reason == "private_address"
    c.trusted_hosts = {"intranet.example.com"}
    assert c.check("http://intranet.example.com").status == S.passed


@pytest.mark.parametrize(
    "address",
    [
        "100.64.0.1",  # shared address space (carrier-grade NAT)
        "169.254.169.254",  # cloud metadata
        "240.0.0.1",  # reserved
        "224.0.0.1",  # multicast
        "::ffff:127.0.0.1",  # IPv4-mapped loopback
        "fd00::1",  # unique local IPv6
    ],
)
def test_non_public_resolved_address_refused(address: str) -> None:
    c = HttpTargetUrlChecker(
        transport=httpx.MockTransport(lambda r: httpx.Response(200)), resolver=lambda h: [address]
    )
    assert c.check("https://myapp.com").reason == "private_address"


@pytest.mark.parametrize(
    "url",
    [
        "http://100.64.0.1/",
        "http://[::ffff:10.0.0.1]/",
        "http://printer.local/",
        "http://metadata.google.internal/",
    ],
)
def test_non_public_literal_or_internal_name_refused(url: str) -> None:
    def resolver(host):
        raise AssertionError("no lookup expected")

    c = HttpTargetUrlChecker(
        transport=httpx.MockTransport(lambda r: httpx.Response(200)), resolver=resolver
    )
    assert c.check(url).reason == "private_address"


def test_one_private_address_among_public_ones_refused() -> None:
    c = HttpTargetUrlChecker(
        transport=httpx.MockTransport(lambda r: httpx.Response(200)),
        resolver=lambda h: ["93.184.216.34", "10.0.0.5"],
    )
    assert c.check("https://myapp.com").reason == "private_address"


def test_host_without_addresses_refused() -> None:
    c = HttpTargetUrlChecker(
        transport=httpx.MockTransport(lambda r: httpx.Response(200)), resolver=lambda h: []
    )
    assert c.check("https://myapp.com").reason == "private_address"


def test_redirect_to_private_address_refused() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "http://127.0.0.1/admin"})

    assert checker(handler).check("https://myapp.com").reason == "private_address"


def test_redirect_to_unsupported_scheme_refused() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "ftp://myapp.com/file"})

    r = checker(handler).check("https://myapp.com")
    assert (r.status, r.reason) == (S.refused, "connection")


def test_tls_error_found_deep_in_the_cause_chain() -> None:
    def handler(req):
        try:
            try:
                raise ssl.SSLError("handshake failure")
            except ssl.SSLError as inner:
                raise OSError("wrapped") from inner
        except OSError as outer:
            raise httpx.ConnectError("connect failed", request=req) from outer

    r = checker(handler).check("https://myapp.com")
    assert (r.status, r.reason) == (S.refused, "tls")
