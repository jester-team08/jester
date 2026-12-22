"""SDD-UT-SET-10 Test.validate() target URL - FR-SET-06, FR-SET-10"""

import pytest
from fakes import make_test


@pytest.mark.parametrize(
    "url",
    [
        "https://myapp.com",
        "http://myapp.com/start",
        "https://sign-up-demo.lovable.app",
    ],
)
def test_valid_urls(url: str) -> None:
    assert make_test(target_url=url).validate() == []


@pytest.mark.parametrize("url", ["myapp.com", "/start", "ftp://myapp.com"])
def test_invalid_urls(url: str) -> None:
    assert make_test(target_url=url).validate() == ["targetUrl"]
