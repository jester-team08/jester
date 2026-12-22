"""SDD-UT-SET-15 Test.addAllowedDomain(host) - FR-SET-36, FR-SET-37"""

import pytest
from fakes import make_test

from app.domain.hosts import DOMAIN_REASONS, HOST_HAS_SCHEME_PORT_OR_PATH, INVALID_HOST


def test_plain_host_is_added() -> None:
    t = make_test(target_url="https://myapp.com")
    assert t.add_allowed_domain("auth.example.com") is None
    assert t.allowed_domains == ["auth.example.com"]


@pytest.mark.parametrize("host", ["https://auth.example.com/login", "auth.example.com:8443"])
def test_scheme_port_or_path(host: str) -> None:
    t = make_test(target_url="https://myapp.com")
    reason = t.add_allowed_domain(host)
    assert reason == HOST_HAS_SCHEME_PORT_OR_PATH
    assert DOMAIN_REASONS[reason] == "Enter only the host name, without https://, a port or a path"
    assert t.allowed_domains == []


@pytest.mark.parametrize("host", ["exa mple.com", "-bad-.com"])
def test_invalid_host_names(host: str) -> None:
    t = make_test(target_url="https://myapp.com")
    assert t.add_allowed_domain(host) == INVALID_HOST
    assert t.allowed_domains == []
