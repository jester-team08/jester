"""TestController (SDD Figure 19): Create Test, Select Personas, Manage Saved Tests, Start."""

from pathlib import PurePath
from uuid import UUID

from fastapi import APIRouter, Response, UploadFile

from app.api.deps import Ctx, fault
from app.api.mappers import persona_out, test_out, test_summary_out
from app.domain import limits
from app.domain.errors import NotFound, Refused
from app.domain.test import FILE_TOO_LARGE, FixtureFile
from app.domain.types import TestDefinition
from app.schemas.api import (
    ERROR_RESPONSES,
    AllowedDomainsOut,
    CredentialsIn,
    FixtureFileOut,
    GenerateForTestIn,
    HostIn,
    PersonaIdsIn,
    PersonaOut,
    SettingsIn,
    SettingsOut,
    StartOut,
    TestDefinitionIn,
    TestOut,
    TestSummaryOut,
)

router = APIRouter(tags=["tests"], responses=ERROR_RESPONSES)


def _definition(body: TestDefinitionIn) -> TestDefinition:
    return TestDefinition(
        name=body.name,
        target_url=body.target_url,
        goal=body.goal,
        success_condition=body.success_condition,
        viewport=body.viewport,
        project_id=body.project_id,
        checkpoints=list(body.checkpoints),
        persona_ids=list(body.persona_ids),
    )


@router.get("/workspaces/{workspace_id}/tests", response_model=list[TestSummaryOut])
def list_tests(workspace_id: UUID, ctx: Ctx) -> list[TestSummaryOut]:
    """UC07-S01 (no tests yet), UC07-S05 and UC27-S01 (the saved tests)."""
    ws = ctx.workspace(workspace_id)
    return [test_summary_out(t) for t in ctx.test_repo.find_by_workspace(ws)]


@router.post("/workspaces/{workspace_id}/tests", response_model=TestOut, status_code=201)
def create_test(workspace_id: UUID, body: TestDefinitionIn, ctx: Ctx) -> TestOut:
    """UC07-S02 Save test; UC07-S03 names the invalid fields (422)."""
    fault("create_test")
    ws = ctx.workspace(workspace_id)
    project = ctx.project_for(ws, body.project_id)
    personas = ctx.personas_for_test(body.persona_ids)
    test = ctx.test_service.create_test(project, _definition(body), personas)
    return test_out(test)


@router.get("/tests/{test_id}", response_model=TestOut)
def get_test(test_id: UUID, ctx: Ctx) -> TestOut:
    return test_out(ctx.test(test_id))


@router.put("/tests/{test_id}", response_model=TestOut)
def update_test(test_id: UUID, body: TestDefinitionIn, ctx: Ctx) -> TestOut:
    """UC27-S02 Save changes: the same checks as Create Test (SRS-FR-SET-03)."""
    fault("update_test")
    test = ctx.test(test_id)
    if body.project_id is not None and body.project_id != test.project.id:
        assert test.project is not None and test.project.workspace is not None
        project = ctx.project_for(test.project.workspace, body.project_id)
        test.project.remove_test(test)
        test.project = project
    personas = ctx.personas_for_test(body.persona_ids, test.personas)
    return test_out(ctx.test_service.edit_test(test, _definition(body), personas))


@router.delete("/tests/{test_id}", status_code=204)
def delete_test(test_id: UUID, ctx: Ctx) -> Response:
    """UC27-S06 Delete test, after the confirmation (SRS-FR-SET-04)."""
    ctx.test_service.delete_test(ctx.test(test_id))
    return Response(status_code=204)


@router.post("/tests/{test_id}/duplicate", response_model=TestOut, status_code=201)
def duplicate_test(test_id: UUID, ctx: Ctx) -> TestOut:
    """UC27-S05: a copy without the login credentials."""
    return test_out(ctx.test_service.duplicate_test(ctx.test(test_id)))


# --- personas of a saved test (UC-08, UC-10) ----------------------------------------------


@router.put("/tests/{test_id}/personas", response_model=TestOut)
def set_personas(test_id: UUID, body: PersonaIdsIn, ctx: Ctx) -> TestOut:
    test = ctx.test(test_id)
    if len(set(body.persona_ids)) > limits.MAX_PERSONAS_PER_TEST:
        raise Refused("persona_limit", max_allowed=limits.MAX_PERSONAS_PER_TEST)
    personas = ctx.personas_for_test(body.persona_ids, test.personas)
    return test_out(ctx.test_service.set_personas(test, personas))


@router.post("/tests/{test_id}/personas/generate", response_model=list[PersonaOut], status_code=201)
def generate_personas(test_id: UUID, body: GenerateForTestIn, ctx: Ctx) -> list[PersonaOut]:
    test = ctx.test(test_id)
    count = body.count
    if isinstance(count, float) and count.is_integer():
        count = int(count)
    personas = ctx.test_service.generate_personas(test, count if isinstance(count, int) else -1)
    return [persona_out(p) for p in personas]


@router.delete("/tests/{test_id}/personas/{persona_id}", response_model=TestOut)
def remove_persona(test_id: UUID, persona_id: UUID, ctx: Ctx) -> TestOut:
    test = ctx.test(test_id)
    persona = next((p for p in test.personas if p.id == persona_id), None)
    if persona is None:
        raise NotFound("persona")
    return test_out(ctx.test_service.remove_persona(test, persona))


# --- advanced settings (UC27-S02 to S04) -------------------------------------------------


@router.put("/tests/{test_id}/credentials", response_model=TestOut)
def set_credentials(test_id: UUID, body: CredentialsIn, ctx: Ctx) -> TestOut:
    """Stored encrypted; the response has only the masked password (SRS-NFR-SEC-01)."""
    test = ctx.test(test_id)
    return test_out(ctx.test_service.set_credentials(test, body.username, body.password))


@router.delete("/tests/{test_id}/credentials", response_model=TestOut)
def remove_credentials(test_id: UUID, ctx: Ctx) -> TestOut:
    return test_out(ctx.test_service.remove_credentials(ctx.test(test_id)))


@router.post("/tests/{test_id}/allowed-domains", response_model=AllowedDomainsOut, status_code=201)
def add_allowed_domain(test_id: UUID, body: HostIn, ctx: Ctx) -> AllowedDomainsOut:
    test = ctx.test(test_id)
    reason = ctx.test_service.add_allowed_domain(test, body.host)
    if reason is not None:
        raise Refused(reason)
    return AllowedDomainsOut(
        target_domain=test.get_target_domain(), allowed_domains=test.allowed_domains
    )


@router.delete("/tests/{test_id}/allowed-domains/{host}", response_model=AllowedDomainsOut)
def remove_allowed_domain(test_id: UUID, host: str, ctx: Ctx) -> AllowedDomainsOut:
    test = ctx.test_service.remove_allowed_domain(ctx.test(test_id), host)
    return AllowedDomainsOut(
        target_domain=test.get_target_domain(), allowed_domains=test.allowed_domains
    )


@router.put("/tests/{test_id}/settings", response_model=SettingsOut)
def change_settings(test_id: UUID, body: SettingsIn, ctx: Ctx) -> SettingsOut:
    test = ctx.test(test_id)
    notes = ctx.test_service.change_settings(
        test, body.form_submission, body.extra_coverage, body.video_recording
    )
    return SettingsOut(
        form_submission=test.form_submission,
        extra_coverage=test.extra_coverage,
        video_recording=test.video_recording,
        notes=notes,
    )


@router.post("/tests/{test_id}/fixture-files", response_model=FixtureFileOut, status_code=201)
async def upload_fixture_file(test_id: UUID, file: UploadFile, ctx: Ctx) -> FixtureFileOut:
    """UC27-S02/S04: up to 5 files of at most 10 MB, no executables (SET-42, SET-43)."""
    test = ctx.test(test_id)
    name = PurePath((file.filename or "").replace("\\", "/")).name
    # Name and extension first, so that an executable is not read at all
    reason = FixtureFile(name, 1).get_refusal_reason()
    if reason is not None:
        raise Refused(reason)
    content = await file.read(FixtureFile.MAX_SIZE_BYTES + 1)
    if len(content) > FixtureFile.MAX_SIZE_BYTES:
        raise Refused(FILE_TOO_LARGE)
    saved = ctx.test_service.attach_fixture_file(test, name, content)
    return FixtureFileOut(file_name=saved.file_name, size_bytes=saved.size_bytes)


@router.delete("/tests/{test_id}/fixture-files/{file_name}", status_code=204)
def remove_fixture_file(test_id: UUID, file_name: str, ctx: Ctx) -> Response:
    test = ctx.test(test_id)
    file = test.find_fixture_file(file_name)
    if file is None:
        raise NotFound("fixture file")
    ctx.test_service.remove_fixture_file(test, file)
    return Response(status_code=204)


# --- Start test (UC07-S06 to S08) ----------------------------------------------------------


@router.post("/tests/{test_id}/start", response_model=StartOut)
def start_test(test_id: UUID, ctx: Ctx) -> StartOut:
    """Only the target URL check: no test execution is created and no personas run."""
    result = ctx.test_service.start_test(ctx.test(test_id))
    return StartOut(
        status=str(result.status), http_status=result.http_status, reason_code=result.reason
    )
