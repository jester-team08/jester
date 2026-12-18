"""SDD-UT-SET-29 TestService.setCredentials(test, username, password) - FR-SET-31, NFR-SEC-01"""

from fakes import (
    InMemoryPersonaRepository,
    InMemoryTestRepository,
    RecordingFileStorage,
    StubChecker,
    StubCipher,
    make_test,
)

from app.domain.types import TargetUrlCheckResult
from app.services.test_service import TestService


def test_only_the_encrypted_value_is_saved() -> None:
    tests, cipher = InMemoryTestRepository(), StubCipher()
    service = TestService(
        tests,
        InMemoryPersonaRepository(tests),
        RecordingFileStorage(),
        cipher,
        StubChecker(TargetUrlCheckResult("passed")),
    )
    t = make_test()
    service.set_credentials(t, "tester", "S3cret!pw")
    assert cipher.encrypted == ["S3cret!pw"]
    saved = tests.saved[-1].credentials
    assert saved.encrypted_password == "enc(S3cret!pw)"
    assert "S3cret!pw" not in (saved.username, saved.encrypted_password)
