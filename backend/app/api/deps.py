"""Request context: the current user, the services, and the access checks of SRS-NFR-SEC-03.

Every controller operation first resolves the user and the workspace through
WorkspaceService (SDD Section 3.1). A persona or a test of a workspace the user cannot access
answers 404, exactly like one that does not exist.
"""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.config import settings
from app.domain.enums import WorkspaceType
from app.domain.errors import NotFound, ValidationFailed
from app.domain.persona import Persona, PersonaLibrary
from app.domain.test import Test
from app.domain.workspace import Project, Workspace
from app.infra.credential_cipher import FernetCredentialCipher
from app.infra.db import session_scope
from app.infra.file_storage import InMemoryFileStorage, S3FileStorage
from app.infra.target_url_checker import HttpTargetUrlChecker
from app.repositories.sql import SqlPersonaRepository, SqlTestRepository, SqlWorkspaceRepository
from app.services.persona_service import PersonaService
from app.services.test_service import TestService
from app.services.workspace_service import WorkspaceService


@lru_cache
def get_cipher() -> FernetCredentialCipher:
    return FernetCredentialCipher(settings.credential_key, settings.app_env)


@lru_cache
def get_file_storage() -> S3FileStorage | InMemoryFileStorage:
    if settings.file_storage == "memory":
        return InMemoryFileStorage()
    return S3FileStorage(
        settings.s3_bucket,
        settings.s3_endpoint_url,
        settings.s3_access_key,
        settings.s3_secret_key,
        settings.s3_region,
    )


@lru_cache
def get_url_checker() -> HttpTargetUrlChecker:
    return HttpTargetUrlChecker(trusted_hosts=settings.trusted_hosts)


def get_session() -> Iterator[Session]:
    yield from session_scope()


# Who generated a persona that is not saved with a test or in a library yet (UC-10): persona id ->
# (user id, time). The tables have no owner for it, so without this any account that knows the id
# could open it. Kept in memory: after a restart an open Generate dialog must generate again.
UNSAVED_PERSONA_LIFETIME = timedelta(days=1)  # as delete_unused_generated() in personas.py
_generated_by: dict[UUID, tuple[UUID, datetime]] = {}


class Context:
    def __init__(self, session: Session, account: str) -> None:
        self.session = session
        self.workspaces = SqlWorkspaceRepository(session)
        self.persona_repo = SqlPersonaRepository(session)
        self.test_repo = SqlTestRepository(session)
        self.workspace_service = WorkspaceService(self.workspaces, account)
        self.persona_service = PersonaService(self.persona_repo, self.test_repo)
        self.test_service = TestService(
            self.test_repo,
            self.persona_repo,
            get_file_storage(),
            get_cipher(),
            get_url_checker(),
            settings.trusted_hosts,
        )
        self.user = self.workspace_service.get_current_user()
        self.account = self.workspace_service.account

    # --- access checks -----------------------------------------------------------------

    def workspace(self, workspace_id: UUID) -> Workspace:
        return self.workspace_service.get_workspace(self.user, workspace_id)

    def _library(self, library_id: UUID) -> PersonaLibrary | None:
        for w in self.user.get_workspaces():
            if w.persona_library.id == library_id:
                return w.persona_library
        return None

    def _project(self, project_id: UUID) -> Project | None:
        for w in self.user.get_workspaces():
            for p in w.projects:
                if p.id == project_id:
                    return p
        return None

    def persona(self, persona_id: UUID) -> Persona:
        persona = self.persona_repo.find_by_id(persona_id)
        if persona is None or not self._attach_persona(persona):
            raise NotFound("persona")
        return persona

    def _attach_persona(self, persona: Persona) -> bool:
        if persona.library is not None:
            library = self._library(persona.library.id)
            if library is None:
                return False
            persona.library = library
            return True
        # a generated persona kept only with its tests: accessible through those tests
        rows = self.persona_repo.test_names_using(persona.id)
        if not rows:  # in no test: only for the account that generated it (SRS-NFR-SEC-03)
            owner = _generated_by.get(persona.id)
            return owner is not None and owner[0] == self.user.id
        workspace_ids = {w.id for w in self.user.get_workspaces()}
        return all(ws in workspace_ids for _, _, ws in rows)

    def remember_generated(self, personas: list[Persona]) -> None:
        """The user may edit these personas and save them with a test or in a library."""
        now = datetime.now(UTC)
        for id, (_, created) in list(_generated_by.items()):
            if created < now - UNSAVED_PERSONA_LIFETIME:
                _generated_by.pop(id, None)
        for p in personas:
            _generated_by[p.id] = (self.user.id, now)

    def test(self, test_id: UUID) -> Test:
        test = self.test_repo.find_by_id(test_id)
        if test is None or test.project is None:
            raise NotFound("test")
        project = self._project(test.project.id)
        if project is None:
            raise NotFound("test")
        test.project = project
        for p in test.personas:  # show the Team label on the persona chips
            if p.library is not None:
                p.library = self._library(p.library.id) or p.library
        return test

    def personas_for_test(
        self, ids: list[UUID], current: list[Persona] | None = None
    ) -> list[Persona]:
        """Resolve the persona ids of a test definition; an unknown or foreign id names the
        field "personas" like any other invalid value."""
        known = {p.id: p for p in current or []}
        unique = list(dict.fromkeys(ids))
        found = {
            p.id: p for p in self.persona_repo.find_many([i for i in unique if i not in known])
        }
        result = []
        for i in unique:
            p = known.get(i) or found.get(i)
            if p is None or (i not in known and not self._attach_persona(p)):
                raise ValidationFailed(["personas"])
            result.append(p)
        return result

    def project_for(self, workspace: Workspace, project_id: UUID | None) -> Project:
        if project_id is not None:
            for p in workspace.projects:
                if p.id == project_id:
                    return p
            raise ValidationFailed(["projectId"])
        return workspace.get_default_project()

    def team_workspace(self, workspace_id: UUID) -> Workspace:
        ws = self.workspace(workspace_id)
        if ws.type != WorkspaceType.team:
            raise NotFound("team workspace")
        return ws


def get_context(
    session: Annotated[Session, Depends(get_session)],
    x_demo_account: Annotated[str | None, Header()] = None,
) -> Context:
    account = (x_demo_account or "demo") if settings.demo_mode else "demo"
    return Context(session, account)


Ctx = Annotated[Context, Depends(get_context)]


def whole_count(count: object) -> int:
    """The number of personas to generate; -1, which is always refused, for anything that is
    not a whole number. JSON numbers like 3.0 count as 3; true and "3" are not numbers."""
    if isinstance(count, float) and count.is_integer():
        return int(count)
    return count if isinstance(count, int) and not isinstance(count, bool) else -1


def fault(endpoint: str) -> None:
    """Staging-only switch for SDD-ST-ERR-01: FAULT_ENDPOINT=<name> makes that endpoint fail."""
    if settings.fault_endpoint and settings.fault_endpoint == endpoint:
        raise RuntimeError(f"fault injected in {endpoint} (FAULT_ENDPOINT)")
