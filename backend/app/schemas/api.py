"""Request and response models: the API contract (docs/api-contract.md).

JSON uses camelCase. Input fields are loosely typed on purpose, so that validate() of the
domain can name every invalid field at once (SRS-FR-SET-27) instead of the first type error.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

Number = int | float


class Model(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# --- errors -------------------------------------------------------------------------------


class ValidationError(Model):
    error: Literal["validation"] = "validation"
    invalid_fields: list[str]


class RefusedError(Model):
    error: Literal["refused"] = "refused"
    code: str
    max_allowed: int | None = None


class NotFoundError(Model):
    error: Literal["not_found"] = "not_found"


class InternalError(Model):
    error: Literal["internal"] = "internal"
    reference_id: str


ERROR_RESPONSES: dict[int | str, dict] = {
    404: {"model": NotFoundError, "description": "Not found, or not yours (SRS-NFR-SEC-03)"},
    422: {"model": ValidationError | RefusedError, "description": "Invalid fields or refused"},
    500: {"model": InternalError, "description": "Internal error with a reference number"},
}

# --- workspaces ---------------------------------------------------------------------------


class WorkspaceOut(Model):
    id: UUID
    type: Literal["individual", "team"]
    name: str
    default_project_id: UUID


class UserOut(Model):
    id: UUID
    name: str
    email: str


class MeOut(Model):
    user: UserOut
    workspaces: list[WorkspaceOut]
    demo_mode: bool
    account: Literal["demo", "empty"]


# --- personas -----------------------------------------------------------------------------

Gender = Literal["female", "male", "non_binary", "prefer_not_to_say"]
Device = Literal["phone", "tablet", "laptop", "desktop"]
TechFamiliarity = Literal["tech_native", "experienced", "inexperienced"]


class PersonaAttributesIn(Model):
    name: str | None = None
    openness: Number | None = None
    conscientiousness: Number | None = None
    extraversion: Number | None = None
    agreeableness: Number | None = None
    neuroticism: Number | None = None
    age: Number | None = None
    gender: str | None = Field(None, description="female, male, non_binary, prefer_not_to_say")
    country: str | None = Field(None, description="ISO 3166-1 alpha-2 code, e.g. TR")
    occupation: str | None = None
    usual_device: str | None = Field(None, description="phone, tablet, laptop, desktop")
    tech_familiarity: str | None = Field(
        None, description="tech_native, experienced, inexperienced"
    )


class PersonaOut(Model):
    id: UUID
    name: str
    openness: int
    conscientiousness: int
    extraversion: int
    agreeableness: int
    neuroticism: int
    age: int
    gender: Gender
    country: str
    occupation: str
    usual_device: Device
    tech_familiarity: TechFamiliarity
    source: Literal["built", "generated"]
    library_id: UUID | None
    workspace_id: UUID | None
    is_team: bool
    created_at: datetime


class GenerateIn(Model):
    count: Number | None = None
    existing_persona_ids: list[UUID] = Field(
        default_factory=list, description="Personas already chosen for the unsaved test"
    )


class GenerateForTestIn(Model):
    count: Number | None = None


class ShareToTeamIn(Model):
    team_workspace_id: UUID


class SaveToLibraryIn(Model):
    workspace_id: UUID


class UsingTestOut(Model):
    test_id: UUID
    name: str


# --- tests --------------------------------------------------------------------------------


class TestDefinitionIn(Model):
    name: str | None = None
    target_url: str | None = None
    goal: str | None = None
    success_condition: str | None = None
    viewport: str | None = Field("desktop", description="mobile, tablet, desktop")
    project_id: UUID | None = None
    checkpoints: list[str] = Field(default_factory=list)
    persona_ids: list[UUID] = Field(default_factory=list)


class CredentialsOut(Model):
    username: str
    masked_password: str


class FixtureFileOut(Model):
    file_name: str
    size_bytes: int


class TestOut(Model):
    id: UUID
    name: str
    target_url: str
    target_domain: str | None
    goal: str
    success_condition: str
    viewport: Literal["mobile", "tablet", "desktop"]
    project_id: UUID
    project_name: str
    workspace_id: UUID
    is_local: bool
    checkpoints: list[str]
    personas: list[PersonaOut]
    allowed_domains: list[str]
    credentials: CredentialsOut | None
    form_submission: bool
    extra_coverage: bool
    video_recording: bool
    fixture_files: list[FixtureFileOut]
    created_at: datetime
    updated_at: datetime


class TestSummaryOut(Model):
    id: UUID
    name: str
    target_url: str
    project_name: str
    viewport: Literal["mobile", "tablet", "desktop"]
    persona_count: int
    updated_at: datetime


class PersonaIdsIn(Model):
    persona_ids: list[UUID]


class CredentialsIn(Model):
    username: str | None = None
    password: str | None = None


class HostIn(Model):
    host: str | None = None


class AllowedDomainsOut(Model):
    target_domain: str | None
    allowed_domains: list[str]


class SettingsIn(Model):
    form_submission: bool
    extra_coverage: bool
    video_recording: bool


class SettingsOut(Model):
    form_submission: bool
    extra_coverage: bool
    video_recording: bool
    notes: list[Literal["extra_coverage_quota", "video_quota"]]


class StartOut(Model):
    status: Literal["passed", "warning", "refused"]
    http_status: int | None
    reason_code: str | None


class DemoResetOut(Model):
    status: Literal["ok"] = "ok"
