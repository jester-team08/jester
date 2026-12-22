"""PersonaController (SDD Figure 19): persona library, Build persona, random generation."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Response

from app.api.deps import Ctx, fault
from app.api.mappers import persona_out
from app.domain.errors import Refused
from app.domain.types import PersonaAttributes
from app.schemas.api import (
    ERROR_RESPONSES,
    GenerateIn,
    PersonaAttributesIn,
    PersonaOut,
    SaveToLibraryIn,
    ShareToTeamIn,
    UsingTestOut,
)

router = APIRouter(tags=["personas"], responses=ERROR_RESPONSES)


def _attributes(body: PersonaAttributesIn) -> PersonaAttributes:
    return PersonaAttributes(**body.model_dump())


def _whole(count: object) -> object:
    return int(count) if isinstance(count, float) and count.is_integer() else count


@router.get("/workspaces/{workspace_id}/personas", response_model=list[PersonaOut])
def list_personas(workspace_id: UUID, ctx: Ctx) -> list[PersonaOut]:
    """UC05-S01/S02: My personas = the individual workspace, Team personas = a team workspace."""
    ws = ctx.workspace(workspace_id)
    return [persona_out(p) for p in ctx.persona_service.list_personas(ws)]


@router.post("/workspaces/{workspace_id}/personas", response_model=PersonaOut, status_code=201)
def create_persona(workspace_id: UUID, body: PersonaAttributesIn, ctx: Ctx) -> PersonaOut:
    """UC09-S02 Save persona; UC09-S03 names every invalid field (422)."""
    fault("create_persona")
    ws = ctx.workspace(workspace_id)
    persona = ctx.persona_service.build_persona(ws.get_persona_library(), _attributes(body))
    return persona_out(persona)


@router.post(
    "/workspaces/{workspace_id}/personas/generate", response_model=list[PersonaOut], status_code=201
)
def generate_personas(workspace_id: UUID, body: GenerateIn, ctx: Ctx) -> list[PersonaOut]:
    """UC10 for a test that is not saved yet. The ids go into TestDefinition.personaIds."""
    ctx.workspace(workspace_id)
    existing = ctx.personas_for_test(body.existing_persona_ids) if body.existing_persona_ids else []
    ctx.persona_repo.delete_unused_generated(datetime.now(UTC) - timedelta(days=1))
    count = _whole(body.count)
    personas = ctx.persona_service.generate_personas(
        count if isinstance(count, int) else -1, 10 - len(existing), existing
    )
    ctx.remember_generated(personas)
    return [persona_out(p) for p in personas]


@router.get("/personas/{persona_id}", response_model=PersonaOut)
def get_persona(persona_id: UUID, ctx: Ctx) -> PersonaOut:
    return persona_out(ctx.persona(persona_id))


@router.put("/personas/{persona_id}", response_model=PersonaOut)
def update_persona(persona_id: UUID, body: PersonaAttributesIn, ctx: Ctx) -> PersonaOut:
    """UC05-S04 Edit (opens UC09-S02 with the saved values)."""
    persona = ctx.persona(persona_id)
    return persona_out(ctx.persona_service.edit_persona(persona, _attributes(body)))


@router.post("/personas/{persona_id}/duplicate", response_model=PersonaOut, status_code=201)
def duplicate_persona(persona_id: UUID, ctx: Ctx) -> PersonaOut:
    persona = ctx.persona(persona_id)
    if persona.library is None:
        raise Refused("not_in_library")
    return persona_out(ctx.persona_service.duplicate_persona(persona))


@router.post("/personas/{persona_id}/share-to-team", response_model=PersonaOut, status_code=201)
def save_to_team_library(persona_id: UUID, body: ShareToTeamIn, ctx: Ctx) -> PersonaOut:
    """UC05-S04 Save to team personas (SRS-FR-PLT-23)."""
    persona = ctx.persona(persona_id)
    team_ws = ctx.team_workspace(body.team_workspace_id)
    return persona_out(ctx.persona_service.share_to_team(persona, team_ws.get_persona_library()))


@router.post("/personas/{persona_id}/save-to-library", response_model=PersonaOut)
def save_to_library(persona_id: UUID, body: SaveToLibraryIn, ctx: Ctx) -> PersonaOut:
    """UC10-S02 Save to library on a generated persona."""
    persona = ctx.persona(persona_id)
    ws = ctx.workspace(body.workspace_id)
    return persona_out(ctx.persona_service.save_to_library(persona, ws.get_persona_library()))


@router.get("/personas/{persona_id}/using-tests", response_model=list[UsingTestOut])
def get_using_tests(persona_id: UUID, ctx: Ctx) -> list[UsingTestOut]:
    """The tests listed in the delete confirmation (UC05-S05)."""
    ctx.persona(persona_id)
    # Changed from the imported build: only tests in the user's own workspaces are named. Before,
    # a team persona also showed the private tests of a teammate (SRS-NFR-SEC-03).
    own = {w.id for w in ctx.user.get_workspaces()}
    return [
        UsingTestOut(test_id=i, name=n)
        for i, n, ws in ctx.persona_repo.test_names_using(persona_id)
        if ws in own
    ]


@router.delete("/personas/{persona_id}", status_code=204)
def delete_persona(persona_id: UUID, ctx: Ctx) -> Response:
    """After the confirmation; removes the persona from its tests (SRS-FR-SET-18)."""
    ctx.persona_service.delete_persona(ctx.persona(persona_id))
    return Response(status_code=204)
