"""WorkspaceRepository, PersonaRepository and TestRepository on PostgreSQL (SDD Figure 19).

The repositories turn rows into the plain domain objects and back. A loaded persona or test
points to small stand-in objects for its library or project; the API layer replaces them with
the objects of the current user's workspaces after the access check (SRS-NFR-SEC-03).
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.domain.enums import (
    Device,
    Gender,
    PersonaSource,
    Role,
    TechFamiliarity,
    Viewport,
    WorkspaceType,
)
from app.domain.persona import Persona, PersonaLibrary
from app.domain.test import Checkpoint, FixtureFile, LoginCredentials, Test
from app.domain.workspace import (
    DEFAULT_PROJECT_NAME,
    Membership,
    Project,
    Team,
    UserAccount,
    Workspace,
)
from app.repositories import tables as t


def _now() -> datetime:
    return datetime.now(UTC)


# --------------------------------------------------------------------------- workspaces


class SqlWorkspaceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_user_by_email(self, email: str) -> UserAccount | None:
        row = self.session.execute(
            select(t.user_account).where(t.user_account.c.email == email)
        ).first()
        if row is None:
            return None
        user = UserAccount(row.name, row.email, row.password_hash, id=row.user_id)
        ws_row = self.session.execute(
            select(t.workspace).where(t.workspace.c.owner_user_id == user.id)
        ).first()
        if ws_row is not None:
            user.individual_workspace = self._workspace(ws_row, owner=user)
        memberships = self.session.execute(
            select(t.team_membership, t.team.c.name)
            .join(t.team, t.team.c.team_id == t.team_membership.c.team_id)
            .where(t.team_membership.c.user_id == user.id)
            .order_by(t.team.c.name)
        ).all()
        for m in memberships:
            team = Team(m.name, id=m.team_id)
            team_ws = self.session.execute(
                select(t.workspace).where(t.workspace.c.team_id == team.id)
            ).first()
            if team_ws is not None:
                team.workspace = self._workspace(team_ws, team=team)
            membership = Membership(user, team, Role(m.role))
            user.memberships.append(membership)
            team.memberships.append(membership)
        return user

    def find_by_user(self, user: UserAccount) -> list[Workspace]:
        return user.get_workspaces()

    def find_by_id(self, id: UUID) -> Workspace | None:
        row = self.session.execute(
            select(t.workspace).where(t.workspace.c.workspace_id == id)
        ).first()
        return self._workspace(row) if row else None

    def save_project(self, project: Project) -> None:
        assert project.workspace is not None
        self.session.execute(
            insert(t.project)
            .values(
                project_id=project.id,
                workspace_id=project.workspace.id,
                name=project.name,
            )
            .on_conflict_do_update(index_elements=["project_id"], set_={"name": project.name})
        )

    def _workspace(self, row, owner: UserAccount | None = None, team: Team | None = None):
        ws = Workspace(WorkspaceType(row.type), id=row.workspace_id, owner=owner, team=team)
        lib = self.session.execute(
            select(t.persona_library.c.library_id).where(t.persona_library.c.workspace_id == ws.id)
        ).scalar()
        if lib is None:  # every workspace keeps exactly one library (KEEPS, 1:1)
            lib = self.session.execute(
                insert(t.persona_library)
                .values(workspace_id=ws.id)
                .returning(t.persona_library.c.library_id)
            ).scalar_one()
        ws.persona_library = PersonaLibrary(id=lib, workspace=ws)
        for p in self.session.execute(
            select(t.project)
            .where(t.project.c.workspace_id == ws.id)
            .order_by(t.project.c.created_at, t.project.c.name)
        ).all():
            ws.projects.append(Project(p.name, ws, id=p.project_id))
        if not any(p.name == DEFAULT_PROJECT_NAME for p in ws.projects):
            self.save_project(ws.get_default_project())
        return ws


# --------------------------------------------------------------------------- personas


def persona_from_row(row) -> Persona:
    p = Persona(source=PersonaSource(row.source), id=row.persona_id, created_at=row.created_at)
    p.name = row.name
    p.openness, p.conscientiousness, p.extraversion = (
        row.openness,
        row.conscientiousness,
        row.extraversion,
    )
    p.agreeableness, p.neuroticism, p.age = row.agreeableness, row.neuroticism, row.age
    p.gender = Gender(t.GENDER_FROM_DB[row.gender])
    p.country = row.country
    p.occupation = row.occupation
    p.usual_device = Device(row.usual_device)
    p.tech_familiarity = TechFamiliarity(t.TECH_FROM_DB[row.tech_familiarity])
    if row.library_id is not None:
        p.library = PersonaLibrary(id=row.library_id)  # stand-in, see module docstring
        p.library.personas.append(p)
    return p


def persona_values(p: Persona) -> dict:
    return dict(
        persona_id=p.id,
        library_id=p.library.id if p.library else None,
        name=p.name,
        openness=p.openness,
        conscientiousness=p.conscientiousness,
        extraversion=p.extraversion,
        agreeableness=p.agreeableness,
        neuroticism=p.neuroticism,
        age=p.age,
        gender=t.GENDER_TO_DB[str(p.gender)],
        country=p.country,
        occupation=p.occupation,
        usual_device=str(p.usual_device),
        tech_familiarity=t.TECH_TO_DB[str(p.tech_familiarity)],
        source=str(p.source),
        created_at=p.created_at,
    )


class SqlPersonaRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_by_id(self, id: UUID) -> Persona | None:
        row = self.session.execute(select(t.persona).where(t.persona.c.persona_id == id)).first()
        return persona_from_row(row) if row else None

    def find_many(self, ids: list[UUID]) -> list[Persona]:
        if not ids:
            return []
        rows = self.session.execute(select(t.persona).where(t.persona.c.persona_id.in_(ids))).all()
        by_id = {r.persona_id: persona_from_row(r) for r in rows}
        return [by_id[i] for i in ids if i in by_id]

    def list_by_library(self, library: PersonaLibrary) -> list[Persona]:
        rows = self.session.execute(
            select(t.persona)
            .where(t.persona.c.library_id == library.id)
            .order_by(t.persona.c.created_at, t.persona.c.name)
        ).all()
        return [persona_from_row(r) for r in rows]

    def find_tests_using(self, persona: Persona) -> list[Test]:
        ids = (
            self.session.execute(
                select(t.test_persona.c.test_id)
                .join(t.test, t.test.c.test_id == t.test_persona.c.test_id)
                .where(t.test_persona.c.persona_id == persona.id)
                .order_by(t.test.c.updated_at.desc(), t.test.c.name)
            )
            .scalars()
            .all()
        )
        repo = SqlTestRepository(self.session)
        return [x for x in (repo.find_by_id(i) for i in ids) if x is not None]

    def test_names_using(self, persona_id: UUID) -> list[tuple[UUID, str, UUID]]:
        """(test id, test name, workspace id) of the tests that use the persona."""
        rows = self.session.execute(
            select(t.test.c.test_id, t.test.c.name, t.project.c.workspace_id)
            .join(t.test_persona, t.test_persona.c.test_id == t.test.c.test_id)
            .join(t.project, t.project.c.project_id == t.test.c.project_id)
            .where(t.test_persona.c.persona_id == persona_id)
            .order_by(t.test.c.updated_at.desc(), t.test.c.name)
        ).all()
        return [(r.test_id, r.name, r.workspace_id) for r in rows]

    def save(self, persona: Persona) -> None:
        values = persona_values(persona)
        update = {k: v for k, v in values.items() if k not in ("persona_id", "created_at")}
        self.session.execute(
            insert(t.persona)
            .values(**values)
            .on_conflict_do_update(index_elements=["persona_id"], set_=update)
        )

    def delete(self, persona: Persona) -> None:
        self.session.execute(delete(t.persona).where(t.persona.c.persona_id == persona.id))

    def delete_unused_generated(self, older_than: datetime) -> int:
        """Generated personas that were never saved with a test (e.g. a closed dialog)."""
        used = select(t.test_persona.c.persona_id)
        result = self.session.execute(
            delete(t.persona).where(
                t.persona.c.library_id.is_(None),
                t.persona.c.persona_id.not_in(used),
                t.persona.c.created_at < older_than,
            )
        )
        return result.rowcount or 0


# --------------------------------------------------------------------------- tests


class SqlTestRepository:
    __test__ = False

    def __init__(self, session: Session) -> None:
        self.session = session

    def find_by_id(self, id: UUID) -> Test | None:
        row = self.session.execute(
            select(t.test, t.project.c.name.label("project_name"), t.project.c.workspace_id)
            .join(t.project, t.project.c.project_id == t.test.c.project_id)
            .where(t.test.c.test_id == id)
        ).first()
        if row is None:
            return None
        return self._load([row])[0]

    def find_by_project(self, project: Project) -> list[Test]:
        rows = self.session.execute(
            select(t.test, t.project.c.name.label("project_name"), t.project.c.workspace_id)
            .join(t.project, t.project.c.project_id == t.test.c.project_id)
            .where(t.test.c.project_id == project.id)
            .order_by(t.test.c.updated_at.desc(), t.test.c.name)
        ).all()
        tests = self._load(rows)
        for x in tests:
            x.project = project
        return tests

    def find_by_workspace(self, workspace: Workspace) -> list[Test]:
        rows = self.session.execute(
            select(t.test, t.project.c.name.label("project_name"), t.project.c.workspace_id)
            .join(t.project, t.project.c.project_id == t.test.c.project_id)
            .where(t.project.c.workspace_id == workspace.id)
            .order_by(t.test.c.updated_at.desc(), t.test.c.name)
        ).all()
        projects = {p.id: p for p in workspace.projects}
        tests = self._load(rows)
        for x in tests:
            assert x.project is not None
            x.project = projects.get(x.project.id, x.project)
        return tests

    def count_personas(self, test_id: UUID) -> int:
        return self.session.execute(
            select(func.count())
            .select_from(t.test_persona)
            .where(t.test_persona.c.test_id == test_id)
        ).scalar_one()

    def _load(self, rows) -> list[Test]:
        ids = [r.test_id for r in rows]
        if not ids:
            return []
        cps, doms, pers, creds, files = {}, {}, {}, {}, {}
        for r in self.session.execute(
            select(t.test_checkpoint)
            .where(t.test_checkpoint.c.test_id.in_(ids))
            .order_by(t.test_checkpoint.c.position)
        ):
            cps.setdefault(r.test_id, []).append(Checkpoint(r.description, r.position))
        for r in self.session.execute(
            select(t.test_allowed_domain)
            .where(t.test_allowed_domain.c.test_id.in_(ids))
            .order_by(t.test_allowed_domain.c.host)
        ):
            doms.setdefault(r.test_id, []).append(r.host)
        for r in self.session.execute(
            select(t.persona, t.test_persona.c.test_id.label("tp_test_id"))
            .join(t.test_persona, t.test_persona.c.persona_id == t.persona.c.persona_id)
            .where(t.test_persona.c.test_id.in_(ids))
            .order_by(t.persona.c.created_at, t.persona.c.name)
        ):
            pers.setdefault(r.tp_test_id, []).append(persona_from_row(r))
        for r in self.session.execute(
            select(t.test_credentials).where(t.test_credentials.c.test_id.in_(ids))
        ):
            c = LoginCredentials()
            c.username, c.encrypted_password = (
                r.username,
                bytes(r.encrypted_password).decode("ascii"),
            )
            creds[r.test_id] = c
        for r in self.session.execute(
            select(t.fixture_file)
            .where(t.fixture_file.c.test_id.in_(ids))
            .order_by(t.fixture_file.c.file_name)
        ):
            files.setdefault(r.test_id, []).append((r.file_name, r.size_bytes, r.storage_key))

        tests = []
        for r in rows:
            project = Project(
                r.project_name,
                Workspace(WorkspaceType.individual, id=r.workspace_id),
                id=r.project_id,
            )  # stand-in, see module docstring
            x = Test(r.name, r.target_url, project, id=r.test_id, created_at=r.created_at)
            x.updated_at = r.updated_at
            x.goal, x.success_condition = r.goal, r.success_condition
            x.viewport = Viewport(r.viewport)
            x.form_submission, x.extra_coverage, x.video_recording = (
                r.form_submission,
                r.extra_coverage,
                r.video_recording,
            )
            x.checkpoints = cps.get(r.test_id, [])
            x.allowed_domains = doms.get(r.test_id, [])
            for p in pers.get(r.test_id, []):
                x.add_persona(p)
            x.credentials = creds.get(r.test_id)
            x.fixture_files = [FixtureFile(n, s, k, x) for n, s, k in files.get(r.test_id, [])]
            project.tests.append(x)
            tests.append(x)
        return tests

    def save(self, test: Test) -> None:
        assert test.project is not None
        s = self.session
        # personas generated for the test exist only with it; make sure their rows exist
        for p in test.personas:
            s.execute(
                insert(t.persona)
                .values(**persona_values(p))
                .on_conflict_do_nothing(index_elements=["persona_id"])
            )
        values = dict(
            test_id=test.id,
            project_id=test.project.id,
            name=test.name,
            target_url=test.target_url,
            is_local=test.is_local_test(),
            goal=test.goal,
            success_condition=test.success_condition,
            viewport=str(test.viewport),
            form_submission=test.form_submission,
            extra_coverage=test.extra_coverage,
            video_recording=test.video_recording,
            created_at=test.created_at,
            updated_at=_now(),
        )
        update = {k: v for k, v in values.items() if k not in ("test_id", "created_at")}
        s.execute(
            insert(t.test)
            .values(**values)
            .on_conflict_do_update(index_elements=["test_id"], set_=update)
        )
        for child in (
            t.test_checkpoint,
            t.test_allowed_domain,
            t.test_persona,
            t.test_credentials,
            t.fixture_file,
        ):
            s.execute(delete(child).where(child.c.test_id == test.id))
        for i, c in enumerate(test.checkpoints, start=1):
            s.execute(
                insert(t.test_checkpoint).values(
                    test_id=test.id, position=i, description=c.description
                )
            )
        for host in test.allowed_domains:
            s.execute(insert(t.test_allowed_domain).values(test_id=test.id, host=host))
        for p in test.personas:
            s.execute(insert(t.test_persona).values(test_id=test.id, persona_id=p.id))
        if test.credentials is not None:
            s.execute(
                insert(t.test_credentials).values(
                    test_id=test.id,
                    username=test.credentials.username,
                    encrypted_password=test.credentials.encrypted_password.encode("ascii"),
                )
            )
        for f in test.fixture_files:
            s.execute(
                insert(t.fixture_file).values(
                    test_id=test.id,
                    file_name=f.file_name,
                    size_bytes=f.size_bytes,
                    storage_key=f.storage_key,
                )
            )
        test.updated_at = values["updated_at"]

    def delete(self, test: Test) -> None:
        # generated personas that are kept only with this test go with it
        orphans = (
            self.session.execute(
                select(t.persona.c.persona_id)
                .join(t.test_persona, t.test_persona.c.persona_id == t.persona.c.persona_id)
                .where(t.test_persona.c.test_id == test.id, t.persona.c.library_id.is_(None))
            )
            .scalars()
            .all()
        )
        self.session.execute(delete(t.test).where(t.test.c.test_id == test.id))
        if orphans:
            used = select(t.test_persona.c.persona_id)
            self.session.execute(
                delete(t.persona).where(
                    t.persona.c.persona_id.in_(orphans), t.persona.c.persona_id.not_in(used)
                )
            )


def first_of_next_month(today: date | None = None) -> date:
    d = today or date.today()
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1)
