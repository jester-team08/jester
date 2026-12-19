"""Domain objects -> response models."""

from app.domain.enums import WorkspaceType
from app.domain.persona import Persona
from app.domain.test import Test
from app.schemas.api import CredentialsOut, FixtureFileOut, PersonaOut, TestOut, TestSummaryOut


def persona_out(p: Persona) -> PersonaOut:
    library = p.library
    workspace = getattr(library, "workspace", None) if library else None
    return PersonaOut(
        id=p.id,
        name=str(p.name),
        openness=p.openness,
        conscientiousness=p.conscientiousness,
        extraversion=p.extraversion,
        agreeableness=p.agreeableness,
        neuroticism=p.neuroticism,
        age=p.age,
        gender=str(p.gender),
        country=str(p.country),
        occupation=str(p.occupation),
        usual_device=str(p.usual_device),
        tech_familiarity=str(p.tech_familiarity),
        source=str(p.source),
        library_id=library.id if library else None,
        workspace_id=workspace.id if workspace is not None else None,
        is_team=workspace is not None and workspace.type == WorkspaceType.team,
        created_at=p.created_at,
    )


def test_out(t: Test) -> TestOut:
    assert t.project is not None and t.project.workspace is not None
    return TestOut(
        id=t.id,
        name=str(t.name),
        target_url=str(t.target_url),
        target_domain=t.get_target_domain(),
        goal=str(t.goal),
        success_condition=str(t.success_condition),
        viewport=str(t.viewport),
        project_id=t.project.id,
        project_name=t.project.name,
        workspace_id=t.project.workspace.id,
        is_local=t.is_local_test(),
        checkpoints=[str(c.description) for c in t.checkpoints],
        personas=[persona_out(p) for p in t.personas],
        allowed_domains=list(t.allowed_domains),
        credentials=CredentialsOut(
            username=t.credentials.username, masked_password=t.credentials.get_masked_password()
        )
        if t.credentials
        else None,
        form_submission=t.form_submission,
        extra_coverage=t.extra_coverage,
        video_recording=t.video_recording,
        fixture_files=[
            FixtureFileOut(file_name=f.file_name, size_bytes=f.size_bytes) for f in t.fixture_files
        ],
        created_at=t.created_at,
        updated_at=t.updated_at,
    )


def test_summary_out(t: Test) -> TestSummaryOut:
    assert t.project is not None
    return TestSummaryOut(
        id=t.id,
        name=str(t.name),
        target_url=str(t.target_url),
        project_name=t.project.name,
        viewport=str(t.viewport),
        persona_count=len(t.personas),
        updated_at=t.updated_at,
    )
