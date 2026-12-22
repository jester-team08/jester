"""SDD-UT-SET-18 Test.changeSettings() - FR-SET-39, SET-40, SET-41, REP-10"""

import pytest
from fakes import make_test

from app.domain.test import NOTE_EXTRA_COVERAGE, NOTE_VIDEO, SETTING_NOTES


@pytest.mark.parametrize(
    ("settings", "notes"),
    [
        ((True, False, False), []),
        ((False, True, False), [NOTE_EXTRA_COVERAGE]),
        ((False, False, True), [NOTE_VIDEO]),
        ((False, True, True), [NOTE_EXTRA_COVERAGE, NOTE_VIDEO]),
    ],
)
def test_notes(settings: tuple[bool, bool, bool], notes: list[str]) -> None:
    t = make_test()
    assert t.change_settings(*settings) == notes
    assert (t.form_submission, t.extra_coverage, t.video_recording) == settings


def test_note_text() -> None:
    assert (
        SETTING_NOTES[NOTE_EXTRA_COVERAGE]
        == "Each run of this test will use additional testing quota"
    )
