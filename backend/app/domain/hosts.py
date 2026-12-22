"""Host name rules for target URLs and allowed domains (SRS-FR-SET-06, SET-35 to SET-37)."""

import ipaddress
import re
from urllib.parse import urlsplit

from app.domain.text import is_storable

_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")

# Reason codes of Test.addAllowedDomain() and the English text of SRS B UC27-S04
HOST_HAS_SCHEME_PORT_OR_PATH = "host_has_scheme_port_or_path"
INVALID_HOST = "invalid_host"
ALREADY_ALLOWED = "already_allowed"
DOMAIN_REASONS = {
    HOST_HAS_SCHEME_PORT_OR_PATH: "Enter only the host name, without https://, a port or a path",
    INVALID_HOST: "This is not a valid host name",
    ALREADY_ALLOWED: "This domain is already allowed",
}


def is_valid_host_name(host: str) -> bool:
    if not host or len(host) > 253 or host.endswith("."):
        return False
    labels = host.split(".")
    if len(labels) < 2:
        return False
    if not all(_LABEL.match(label) for label in labels):
        return False
    return not labels[-1].isdigit()


def allowed_domain_refusal(raw: str) -> str | None:
    """None when ``raw`` is a plain host name, otherwise the reason code."""
    text = raw.strip().lower()
    if "://" in text or "/" in text or ":" in text or "?" in text or "#" in text:
        return HOST_HAS_SCHEME_PORT_OR_PATH
    if not is_valid_host_name(text):
        return INVALID_HOST
    return None


def url_host(url: str) -> str | None:
    try:
        return urlsplit(url).hostname
    except ValueError:
        return None


def is_absolute_http_url(url: object) -> bool:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        return False
    if not is_storable(url):
        return False
    try:
        parts = urlsplit(url)
        _ = parts.port  # raises ValueError for an invalid port
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.hostname)


def target_domain(url: str) -> str | None:
    """The domain that is always allowed: the host of the target URL without "www."."""
    host = url_host(url)
    if host is None:
        return None
    return host[4:] if host.startswith("www.") and host.count(".") >= 2 else host


def host_matches(host: str, domain: str) -> bool:
    """``domain`` and its subdomains match; "myapp.com.evil.net" does not match myapp.com."""
    host, domain = host.lower().rstrip("."), domain.lower()
    return host == domain or host.endswith("." + domain)


def is_local_host(host: str | None) -> bool:
    """localhost, *.localhost, or a loopback / private / link-local IP literal (SET-07)."""
    if not host:
        return False
    host = host.lower()
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    return ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_unspecified
