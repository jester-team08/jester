"""SDD-UT-SET-27 TestService.startTest(test) - FR-SET-08, FR-SET-09"""

import pytest
from fakes import (
    InMemoryPersonaRepository,
    InMemoryTestRepository,
    RecordingFileStorage,
    StubChecker,
    StubCipher,
    make_test,
)

from app.domain.enums import TargetCheckStatus as S
from app.domain.types import TargetUrlCheckResult
from app.services.test_service import TestService


@pytest.mark.parametrize(
    "result",
    [
        TargetUrlCheckResult(S.passed, 200, "ok"),
        TargetUrlCheckResult(S.warning, 404, "client_error"),
        TargetUrlCheckResult(S.refused, None, "timeout"),
    ],
)
def test_returns_the_check_result_and_creates_nothing(result: TargetUrlCheckResult) -> None:
    tests = InMemoryTestRepository()
    service = TestService(
        tests,
        InMemoryPersonaRepository(tests),
        RecordingFileStorage(),
        StubCipher(),
        StubChecker(result),
    )
    assert service.start_test(make_test()) == result
    assert tests.saved == []  # no test execution is created and no credits are taken


def test_local_test_is_refused() -> None:
    tests = InMemoryTestRepository()
    checker = StubChecker(TargetUrlCheckResult(S.passed))
    service = TestService(
        tests, InMemoryPersonaRepository(tests), RecordingFileStorage(), StubCipher(), checker
    )
    assert service.start_test(make_test(target_url="http://localhost:3000")).reason == "local_test"
    assert checker.urls == []
