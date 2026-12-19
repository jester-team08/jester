"""Data types of SDD Figure 20."""

from dataclasses import dataclass, field
from uuid import UUID

from app.domain.enums import TargetCheckStatus


@dataclass
class PersonaAttributes:
    """Values of the Build persona screen. Types are loose on purpose: validate() names
    every wrong field instead of failing on the first one."""

    name: object = None
    openness: object = None
    conscientiousness: object = None
    extraversion: object = None
    agreeableness: object = None
    neuroticism: object = None
    age: object = None
    gender: object = None
    country: object = None
    occupation: object = None
    usual_device: object = None
    tech_familiarity: object = None


@dataclass
class TestDefinition:
    """Values of the Create Test screen. ``checkpoints`` and ``persona_ids`` are used by
    TestService.createTest() as in the pseudocode of SDD Section 3.1."""

    __test__ = False  # not a pytest test class

    name: object = None
    target_url: object = None
    goal: object = None
    success_condition: object = None
    viewport: object = "desktop"
    project_id: UUID | None = None
    checkpoints: list[object] = field(default_factory=list)
    persona_ids: list[UUID] = field(default_factory=list)


@dataclass(frozen=True)
class TargetUrlCheckResult:
    """Result of the target URL check (SRS-FR-SET-08, SRS-FR-SET-09).

    ``reason`` is a code: ok, client_error, server_error, timeout, dns, connection, tls,
    invalid_url, local_test, private_address.
    """

    status: TargetCheckStatus
    http_status: int | None = None
    reason: str | None = None
