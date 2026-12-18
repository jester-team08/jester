"""SDD-UT-SET-14 Test (new instance) - FR-SET-29, FR-SET-39, FR-SET-40, FR-REP-10"""

from app.domain.enums import Viewport
from app.domain.workspace import Project


def test_defaults_of_a_new_test() -> None:
    test = Project("Default project").create_test("Sign-up flow", "https://myapp.com")
    assert (test.viewport, test.form_submission, test.extra_coverage, test.video_recording) == (
        Viewport.desktop,
        False,
        False,
        False,
    )


def test_form_submission_on_for_a_local_test() -> None:
    test = Project("Default project").create_test("Local", "http://localhost:3000")
    assert test.form_submission is True
