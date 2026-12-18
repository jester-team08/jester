"""SDD-UT-SET-20 Test.duplicate() - FR-SET-04"""

from fakes import StubCipher, make_test


def test_copy_without_credentials() -> None:
    t = make_test(personas=3)
    t.add_checkpoint("The sign-up form is shown")
    t.add_allowed_domain("auth.example.com")
    t.change_settings(True, True, False)
    t.set_credentials("tester", "S3cret!pw", StubCipher())

    copy = t.duplicate()

    assert copy.id != t.id and copy.name == "Sign-up flow (copy)" and copy.project is t.project
    assert (copy.target_url, copy.goal, copy.success_condition, copy.viewport) == (
        t.target_url,
        t.goal,
        t.success_condition,
        t.viewport,
    )
    assert [p.id for p in copy.personas] == [p.id for p in t.personas]
    assert [c.description for c in copy.checkpoints] == ["The sign-up form is shown"]
    assert copy.allowed_domains == ["auth.example.com"]
    assert (copy.form_submission, copy.extra_coverage, copy.video_recording) == (True, True, False)
    assert copy.credentials is None
