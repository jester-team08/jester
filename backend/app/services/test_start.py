"""Start test (UC07): check the target URL first, then start.

Running personas is not part of the first increment, so a passed check only reports success.
"""

from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

from app.config import settings
from app.services.target_url_checker import TargetUrlChecker, UrlCheckResult

# Returns the target URL of a test, or None when the test does not exist (or is not the user's).
TargetUrlLookup = Callable[[str], Awaitable[str | None]]


class TestNotFoundError(Exception):
    pass


def default_checker() -> TargetUrlChecker:
    demo_host = urlsplit(settings.test_server_url).hostname
    return TargetUrlChecker(allowed_hosts=frozenset({demo_host} if demo_host else set()))


async def start_test(
    test_id: str, lookup: TargetUrlLookup, checker: TargetUrlChecker
) -> UrlCheckResult:
    url = await lookup(test_id)
    if url is None:
        raise TestNotFoundError(test_id)
    return await checker.check(url)
