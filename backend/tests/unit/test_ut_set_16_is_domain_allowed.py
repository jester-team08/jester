"""SDD-UT-SET-16 Test.isDomainAllowed(host), removeAllowedDomain(host)

Traces to FR-SET-35, FR-SET-36, FR-SET-38."""

import pytest
from fakes import make_test


@pytest.fixture
def test_with_domain():
    t = make_test(target_url="https://myapp.com")
    t.add_allowed_domain("auth.example.com")
    return t


@pytest.mark.parametrize(
    ("host", "allowed"),
    [
        ("myapp.com", True),
        ("api.myapp.com", True),
        ("login.auth.example.com", True),
        ("notmyapp.com", False),
        ("myapp.com.evil.net", False),
    ],
)
def test_allowed(test_with_domain, host: str, allowed: bool) -> None:
    assert test_with_domain.is_domain_allowed(host) is allowed


def test_remove(test_with_domain) -> None:
    test_with_domain.remove_allowed_domain("auth.example.com")
    assert test_with_domain.is_domain_allowed("auth.example.com") is False
    assert test_with_domain.is_domain_allowed("myapp.com") is True
