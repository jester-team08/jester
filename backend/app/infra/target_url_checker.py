"""TargetUrlChecker (SDD Figure 19): the check made when a saved test is started.

SRS-FR-SET-08: refused when the host cannot be resolved, the connection or TLS handshake
fails, no response arrives within 30 s, or the status is 500 or higher.
SRS-FR-SET-09: a status from 400 to 499 gives a warning.
"""

import ipaddress
import socket
import ssl
from collections.abc import Callable
from urllib.parse import urlsplit

import httpx

from app.domain import hosts, limits
from app.domain.enums import TargetCheckStatus
from app.domain.types import TargetUrlCheckResult

Resolver = Callable[[str], list[str]]


def resolve_host(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    return sorted({info[4][0] for info in infos})


class _PrivateAddress(Exception):
    pass


class HttpTargetUrlChecker:
    def __init__(
        self,
        timeout_seconds: float = limits.TARGET_CHECK_TIMEOUT_SECONDS,
        trusted_hosts: list[str] | None = None,
        transport: httpx.BaseTransport | None = None,
        resolver: Resolver | None = None,
    ) -> None:
        self.timeout_seconds = timeout_seconds
        # Hosts that may resolve to a private address, e.g. the test web server TS in Docker
        self.trusted_hosts = {h.lower() for h in (trusted_hosts or [])}
        self.transport = transport
        self.resolver = resolver or resolve_host

    def check(self, url: str) -> TargetUrlCheckResult:
        if not hosts.is_absolute_http_url(url):
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "invalid_url")
        try:
            self._check_host(urlsplit(url).hostname or "")
        except socket.gaierror:
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "dns")
        except _PrivateAddress:
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "private_address")

        def on_request(request: httpx.Request) -> None:  # also checks every redirect
            self._check_host(request.url.host)

        try:
            with httpx.Client(
                timeout=httpx.Timeout(self.timeout_seconds),
                follow_redirects=True,
                max_redirects=10,
                transport=self.transport,
                event_hooks={"request": [on_request]},
                headers={"User-Agent": "Jester target URL check"},
            ) as client:
                with client.stream("GET", url) as response:
                    status = response.status_code
        except httpx.TimeoutException:
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "timeout")
        except socket.gaierror:
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "dns")
        except _PrivateAddress:
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "private_address")
        except httpx.TooManyRedirects:
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "connection")
        except (httpx.ConnectError, httpx.NetworkError, httpx.ProtocolError) as exc:
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, _connect_reason(exc))
        except ssl.SSLError:
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "tls")

        if status >= 500:
            return TargetUrlCheckResult(TargetCheckStatus.refused, status, "server_error")
        if status >= 400:
            return TargetUrlCheckResult(TargetCheckStatus.warning, status, "client_error")
        return TargetUrlCheckResult(TargetCheckStatus.passed, status, "ok")

    def _check_host(self, host: str) -> None:
        host = host.lower()
        if host in self.trusted_hosts:
            return
        if hosts.is_local_host(host):
            raise _PrivateAddress(host)
        try:
            ipaddress.ip_address(host.strip("[]"))
            return  # a public IP literal needs no lookup
        except ValueError:
            pass
        for address in self.resolver(host):
            if hosts.is_local_host(address):
                raise _PrivateAddress(host)


def _connect_reason(exc: Exception) -> str:
    text = repr(exc).lower()
    cause = exc.__cause__ or exc.__context__
    if isinstance(cause, ssl.SSLError) or "ssl" in text or "certificate" in text:
        return "tls"
    if (
        isinstance(cause, socket.gaierror)
        or "name or service not known" in text
        or "nodename nor servname" in text
        or "getaddrinfo" in text
    ):
        return "dns"
    return "connection"
