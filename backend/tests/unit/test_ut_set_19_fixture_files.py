"""SDD-UT-SET-19 Test.addFixtureFile(), FixtureFile.validate(), getRefusalReason()

Traces to FR-SET-42, FR-SET-43."""

import pytest
from fakes import make_test

from app.domain.test import EXECUTABLE_FILE, FILE_TOO_LARGE, FIXTURE_LIMIT


def test_exactly_10_mb_is_added() -> None:
    t = make_test()
    f = t.add_fixture_file("data.csv", 10_485_760)
    assert f.validate() is True and t.fixture_files == [f]


def test_one_byte_over_10_mb() -> None:
    t = make_test()
    f = t.add_fixture_file("video.mp4", 10_485_761)
    assert f.get_refusal_reason() == FILE_TOO_LARGE and t.fixture_files == []


@pytest.mark.parametrize(
    "name",
    [
        "setup.exe",
        "setup.msi",
        "run.bat",
        "run.cmd",
        "run.sh",
        "app.apk",
        "img.dmg",
        "My.app",
        "SETUP.EXE",
    ],
)
def test_executables(name: str) -> None:
    t = make_test()
    assert t.add_fixture_file(name, 1024).get_refusal_reason() == EXECUTABLE_FILE
    assert t.fixture_files == []


def test_sixth_file() -> None:
    t = make_test()
    for i in range(5):
        t.add_fixture_file(f"file{i}.pdf", 1000)
    f = t.add_fixture_file("photo.png", 2000)
    assert f.get_refusal_reason() == FIXTURE_LIMIT and len(t.fixture_files) == 5
