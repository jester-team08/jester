"""WorkspaceService (SDD Figure 19). Every request starts here (SRS-NFR-SEC-03)."""

from uuid import UUID

from app.domain.errors import NotFound
from app.domain.workspace import UserAccount, Workspace
from app.services.ports import WorkspaceRepository

DEMO_ACCOUNTS = {"demo": "demo@jester.test", "empty": "empty@jester.test"}


class WorkspaceService:
    def __init__(self, workspace_repository: WorkspaceRepository, account: str = "demo") -> None:
        self.workspace_repository = workspace_repository
        self.account = account if account in DEMO_ACCOUNTS else "demo"

    def get_current_user(self) -> UserAccount:
        """The First Increment has no login: the demo account (or, in the demo, the empty
        demo account chosen with the Demo menu) is the current user."""
        user = self.workspace_repository.find_user_by_email(DEMO_ACCOUNTS[self.account])
        if user is None:
            raise NotFound("demo account missing: run `make seed`")
        return user

    def get_workspace(self, user: UserAccount, workspace_id: UUID) -> Workspace:
        """Refuses (404) when UserAccount.canAccess() is false."""
        for w in user.get_workspaces():
            if w.id == workspace_id and user.can_access(w):
                return w
        raise NotFound("workspace")

    def check_access(self, user: UserAccount, workspace_id: UUID | None) -> Workspace:
        if workspace_id is None:
            raise NotFound("workspace")
        return self.get_workspace(user, workspace_id)
