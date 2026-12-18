"""UserAccount, Team, Membership, Workspace and Project (SDD Figure 18)."""

from __future__ import annotations

from uuid import UUID, uuid4

from app.domain.enums import Role, WorkspaceType
from app.domain.persona import PersonaLibrary
from app.domain.test import Test

DEFAULT_PROJECT_NAME = "Default project"


class Project:
    def __init__(self, name: str, workspace: Workspace | None = None, id: UUID | None = None):
        self.id = id or uuid4()
        self.name = name
        self.workspace = workspace
        self.tests: list[Test] = []

    def create_test(self, name: object, target_url: object) -> Test:
        test = Test(name, target_url, self)
        self.tests.append(test)
        return test

    def get_tests(self) -> list[Test]:
        return list(self.tests)

    def remove_test(self, test: Test) -> None:
        self.tests = [t for t in self.tests if t is not test]


class Workspace:
    def __init__(
        self,
        type: WorkspaceType,
        id: UUID | None = None,
        owner: UserAccount | None = None,
        team: Team | None = None,
    ) -> None:
        self.id = id or uuid4()
        self.type = type
        self.owner = owner
        self.team = team
        self.projects: list[Project] = []
        self.persona_library = PersonaLibrary(workspace=self)

    def get_projects(self) -> list[Project]:
        return list(self.projects)

    def get_persona_library(self) -> PersonaLibrary:
        return self.persona_library

    def get_default_project(self) -> Project:
        for p in self.projects:
            if p.name == DEFAULT_PROJECT_NAME:
                return p
        project = Project(DEFAULT_PROJECT_NAME, self)
        self.projects.insert(0, project)
        return project

    @property
    def display_name(self) -> str:
        if self.type == WorkspaceType.team and self.team is not None:
            return self.team.name
        return self.owner.name if self.owner is not None else ""


class Membership:
    def __init__(self, user: UserAccount, team: Team, role: Role, id: UUID | None = None):
        self.id = id or uuid4()
        self.user = user
        self.team = team
        self.role = role

    def is_admin(self) -> bool:
        return self.role == Role.admin


class Team:
    MAX_MEMBERS = 10

    def __init__(self, name: str, id: UUID | None = None) -> None:
        self.id = id or uuid4()
        self.name = name
        self.workspace = Workspace(WorkspaceType.team, team=self)
        self.memberships: list[Membership] = []

    def get_members(self) -> list[UserAccount]:
        return [m.user for m in self.memberships]

    def has_admin(self) -> bool:
        return any(m.is_admin() for m in self.memberships)


class UserAccount:
    def __init__(
        self, name: str, email: str, password_hash: str = "", id: UUID | None = None
    ) -> None:
        self.id = id or uuid4()
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.individual_workspace = Workspace(WorkspaceType.individual, owner=self)
        self.memberships: list[Membership] = []

    def get_workspaces(self) -> list[Workspace]:
        return [self.individual_workspace] + [m.team.workspace for m in self.memberships]

    def can_access(self, workspace: Workspace) -> bool:
        """SRS-NFR-SEC-03: own individual workspace, or the workspace of a team of the user."""
        return any(w.id == workspace.id for w in self.get_workspaces())

    def join(self, team: Team, role: Role = Role.member) -> Membership:
        m = Membership(self, team, role)
        self.memberships.append(m)
        team.memberships.append(m)
        return m
