"""SDD-UT-SET-28 TestService.attachFixtureFile(), removeFixtureFile(), deleteTest()

Traces to FR-SET-42, FR-SET-43, FR-SET-04."""

import pytest
from fakes import (
    InMemoryPersonaRepository,
    InMemoryTestRepository,
    RecordingFileStorage,
    StubChecker,
    StubCipher,
    make_test,
)

from app.domain.errors import Refused
from app.domain.types import TargetUrlCheckResult
from app.services.test_service import TestService

MB = 1024 * 1024


@pytest.fixture
def setup():
    tests, storage = InMemoryTestRepository(), RecordingFileStorage()
    service = TestService(
        tests,
        InMemoryPersonaRepository(tests),
        storage,
        StubCipher(),
        StubChecker(TargetUrlCheckResult("passed")),
    )
    return service, storage


def test_valid_file_is_stored_once(setup) -> None:
    service, storage = setup
    f = service.attach_fixture_file(make_test(), "photo.png", b"x" * 2 * MB)
    assert [c[0] for c in storage.calls] == ["put"] and storage.calls[0][1] == f.storage_key


@pytest.mark.parametrize(
    ("name", "size", "reason"),
    [
        ("setup.exe", 10, "executable_file"),
        ("big.mp4", 11 * MB, "file_too_large"),
    ],
)
def test_refused_file_is_not_stored(setup, name: str, size: int, reason: str) -> None:
    service, storage = setup
    with pytest.raises(Refused) as err:
        service.attach_fixture_file(make_test(), name, b"x" * size)
    assert err.value.code == reason and storage.calls == []


def test_remove_deletes_the_object(setup) -> None:
    service, storage = setup
    t = make_test()
    f = service.attach_fixture_file(t, "cv.pdf", b"pdf")
    service.remove_fixture_file(t, f)
    assert storage.calls[-1] == ("delete", f.storage_key)


def test_delete_test_deletes_both_objects(setup) -> None:
    service, storage = setup
    t = make_test()
    keys = [service.attach_fixture_file(t, n, b"data").storage_key for n in ("a.pdf", "b.png")]
    service.delete_test(t)
    assert [c for c in storage.calls if c[0] == "delete"] == [("delete", k) for k in keys]
