"""Request and response models: the API contract (docs/api-contract.md).

JSON uses camelCase. The form fields are not checked here on purpose (``Unchecked``): the
contract shows their types, but validate() of the domain names every invalid field at once
(SRS-FR-SET-27). A check here would name only the type errors, and would turn true into 1.
"""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SkipValidation
from pydantic.alias_generators import to_camel

Number = int | float
UncheckedText = Annotated[str | None, SkipValidation]
UncheckedNumber = Annotated[Number | None, SkipValidation]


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
    name: UncheckedText = None
    openness: UncheckedNumber = None
    conscientiousness: UncheckedNumber = None
    extraversion: UncheckedNumber = None
    agreeableness: UncheckedNumber = None
    neuroticism: UncheckedNumber = None
    age: UncheckedNumber = None
    gender: UncheckedText = Field(None, description="female, male, non_binary, prefer_not_to_say")
    country: UncheckedText = Field(None, description="ISO 3166-1 alpha-2 code, e.g. TR")
    occupation: UncheckedText = None
    usual_device: UncheckedText = Field(None, description="phone, tablet, laptop, desktop")
    tech_familiarity: UncheckedText = Field(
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
    count: UncheckedNumber = None
    existing_persona_ids: list[UUID] = Field(
        default_factory=list, description="Personas already chosen for the unsaved test"
    )


class GenerateForTestIn(Model):
    count: UncheckedNumber = None


class ShareToTeamIn(Model):
    team_workspace_id: UUID


class SaveToLibraryIn(Model):
    workspace_id: UUID


class UsingTestOut(Model):
    test_id: UUID
    name: str


# --- tests --------------------------------------------------------------------------------


class TestDefinitionIn(Model):
    name: UncheckedText = None
    target_url: UncheckedText = None
    goal: UncheckedText = None
    success_condition: UncheckedText = None
    viewport: UncheckedText = Field("desktop", description="mobile, tablet, desktop")
    project_id: UUID | None = None
    checkpoints: Annotated[list[str], SkipValidation] = Field(default_factory=list)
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
    username: UncheckedText = None
    password: UncheckedText = None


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
