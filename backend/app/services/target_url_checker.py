"""Checks that a test's target URL can be reached before the test starts (SRS-FR-SET-08, SET-09).

Result:
- passed: the site answered with 2xx or 3xx (redirects are followed)
- warning: the site answered with 4xx; the user may start anyway
- refused: DNS, connection, TLS, timeout, 5xx, or a local/private host
"""

import asyncio
import ipaddress
import socket
import ssl
from dataclasses import dataclass
from enum import StrEnum
from urllib.parse import urlsplit

import httpx

TIMEOUT_SECONDS = 30.0


class CheckStatus(StrEnum):
    PASSED = "passed"
    WARNING = "warning"
    REFUSED = "refused"


class RefusalReason(StrEnum):
    INVALID_URL = "invalid_url"
    PRIVATE_HOST = "private_host"
    DNS = "dns"
    CONNECTION = "connection"
    TLS = "tls"
    TIMEOUT = "timeout"
    SERVER_ERROR = "server_error"


@dataclass(frozen=True)
class UrlCheckResult:
    status: CheckStatus
    http_status: int | None = None
    reason: RefusalReason | None = None


class _PrivateHostError(Exception):
    pass


class _DnsError(Exception):
    pass


def _is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    return ip.is_global and not ip.is_multicast


async def _resolve(host: str) -> list[str]:
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise _DnsError(host) from exc
    return [info[4][0] for info in infos]


class TargetUrlChecker:
    """`allowed_hosts` lists hosts that skip the private-address rule (the demo test server)."""

    def __init__(
        self,
        allowed_hosts: frozenset[str] = frozenset(),
        timeout: float = TIMEOUT_SECONDS,
        transport: httpx.AsyncBaseTransport | None = None,
        resolver=_resolve,
    ) -> None:
        self._allowed_hosts = frozenset(h.lower() for h in allowed_hosts)
        self._timeout = timeout
        self._transport = transport
        self._resolve = resolver

    async def _check_host(self, host: str) -> None:
        host = host.lower().strip("[]")
        if host in self._allowed_hosts:
            return
        try:
            addresses = [str(ipaddress.ip_address(host))]
        except ValueError:
            if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
                raise _PrivateHostError(host) from None
            addresses = await self._resolve(host)
        if not addresses or not all(_is_public(a) for a in addresses):
            raise _PrivateHostError(host)

    async def check(self, url: str) -> UrlCheckResult:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return UrlCheckResult(CheckStatus.REFUSED, reason=RefusalReason.INVALID_URL)

        async def guard(request: httpx.Request) -> None:
            # Runs for the first request and for every redirect hop.
            await self._check_host(request.url.host)

        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                follow_redirects=True,
                transport=self._transport,
                event_hooks={"request": [guard]},
            ) as client:
                response = await client.get(url)
        except _PrivateHostError:
            return UrlCheckResult(CheckStatus.REFUSED, reason=RefusalReason.PRIVATE_HOST)
        except _DnsError:
            return UrlCheckResult(CheckStatus.REFUSED, reason=RefusalReason.DNS)
        except httpx.TimeoutException:
            return UrlCheckResult(CheckStatus.REFUSED, reason=RefusalReason.TIMEOUT)
        except httpx.ConnectError as exc:
            return UrlCheckResult(CheckStatus.REFUSED, reason=_connect_reason(exc))
        except httpx.TooManyRedirects:
            return UrlCheckResult(CheckStatus.REFUSED, reason=RefusalReason.CONNECTION)
        except httpx.TransportError:
            return UrlCheckResult(CheckStatus.REFUSED, reason=RefusalReason.CONNECTION)

        code = response.status_code
        if code >= 500:
            return UrlCheckResult(CheckStatus.REFUSED, code, RefusalReason.SERVER_ERROR)
        if code >= 400:
            return UrlCheckResult(CheckStatus.WARNING, code)
        return UrlCheckResult(CheckStatus.PASSED, code)


def _connect_reason(exc: httpx.ConnectError) -> RefusalReason:
    cause: BaseException | None = exc
    while cause is not None:
        if isinstance(cause, ssl.SSLError):
            return RefusalReason.TLS
        if isinstance(cause, socket.gaierror):
            return RefusalReason.DNS
        cause = cause.__cause__ or cause.__context__
    text = str(exc).lower()
    if "ssl" in text or "certificate" in text or "tls" in text:
        return RefusalReason.TLS
    return RefusalReason.CONNECTION
