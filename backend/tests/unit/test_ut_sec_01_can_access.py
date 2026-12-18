"""SDD-UT-SEC-01 UserAccount.canAccess(workspace) - NFR-SEC-03, FR-PLT-23"""

from app.domain.enums import Role
from app.domain.workspace import Team, UserAccount


def test_own_and_team_workspaces_only() -> None:
    demo, other_user = UserAccount("Demo", "demo@x"), UserAccount("Other", "o@x")
    demo_team, other_team = Team("Demo team"), Team("Other team")
    demo.join(demo_team, Role.admin)
    other_user.join(other_team, Role.admin)

    assert demo.can_access(demo.individual_workspace) is True
    assert demo.can_access(demo_team.workspace) is True
    assert demo.can_access(other_team.workspace) is False
    assert demo.can_access(other_user.individual_workspace) is False
