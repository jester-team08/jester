"""SDD-UT-SET-23 Workspace.getDefaultProject(), Project.createTest(name, targetUrl) - FR-SET-02"""

from app.domain.workspace import UserAccount


def test_default_project_and_create_test() -> None:
    demo = UserAccount("Demo", "demo@jester.test")
    project = demo.individual_workspace.get_default_project()
    assert project.name == "Default project"
    project.create_test("Sign-up flow", "https://myapp.com")
    assert "Sign-up flow" in [t.name for t in project.get_tests()]
