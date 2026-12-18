"""SDD-UT-SET-21 Test.canBeDeleted(), delete(), Project.getTests() - FR-SET-04"""

from app.domain.workspace import Project


def test_delete_removes_from_project() -> None:
    project = Project("Default project")
    test = project.create_test("Sign-up flow", "https://myapp.com")
    assert test.can_be_deleted() is True
    test.delete()
    assert "Sign-up flow" not in [t.name for t in project.get_tests()]
