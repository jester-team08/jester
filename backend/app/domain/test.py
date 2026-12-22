"""Test and the classes it owns: Checkpoint, TestCredentials, FixtureFile (SDD Figure 18)."""

from __future__ import annotations

import random
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Protocol
from uuid import UUID, uuid4

from app.domain import hosts, limits
from app.domain.enums import Viewport, parse_enum
from app.domain.errors import Refused
from app.domain.persona import Persona
from app.domain.text import is_storable
from app.domain.types import TargetUrlCheckResult, TestDefinition

if TYPE_CHECKING:
    from app.domain.workspace import Project

# Notes of Test.changeSettings() (SRS-FR-SET-41, SRS-FR-REP-10, amounts of SRS-FR-PLT-26)
NOTE_EXTRA_COVERAGE = "extra_coverage_quota"
NOTE_VIDEO = "video_quota"
SETTING_NOTES = {
    NOTE_EXTRA_COVERAGE: "Each run of this test will use additional testing quota",
    NOTE_VIDEO: "Each run of this test will use 1 additional credit for the video recording",
}

# Refusal reasons of FixtureFile.getRefusalReason() (SRS-FR-SET-42, SRS-FR-SET-43)
EXECUTABLE_FILE = "executable_file"
FILE_TOO_LARGE = "file_too_large"
EMPTY_FILE = "empty_file"
FIXTURE_LIMIT = "fixture_limit"
DUPLICATE_FILE_NAME = "duplicate_file_name"
INVALID_FILE_NAME = "invalid_file_name"
FIXTURE_REASONS = {
    EXECUTABLE_FILE: "Executable files are not allowed",
    FILE_TOO_LARGE: "The file is larger than 10 MB",
    EMPTY_FILE: "The file is empty",
    FIXTURE_LIMIT: "A test can have at most 5 fixture files",
    DUPLICATE_FILE_NAME: "A file with this name is already attached",
    INVALID_FILE_NAME: "The file name is not valid",
}


class CredentialCipher(Protocol):
    def encrypt(self, plain_text: str) -> str: ...
    def decrypt(self, cipher_text: str) -> str: ...


class TargetUrlChecker(Protocol):
    def check(self, url: str) -> TargetUrlCheckResult: ...


class Checkpoint:
    MAX_LENGTH = limits.CHECKPOINT_MAX_LENGTH

    def __init__(self, description: object, order: int = 0, id: UUID | None = None) -> None:
        self.id = id or uuid4()
        self.order = order
        self.description = description.strip() if isinstance(description, str) else description

    def validate(self) -> bool:
        d = self.description
        return (
            isinstance(d, str) and bool(d.strip()) and len(d) <= self.MAX_LENGTH and is_storable(d)
        )


class TestCredentials:
    __test__ = False  # not a pytest test class

    MASK = "•" * 10  # fixed length, so the mask does not reveal the password length

    def __init__(self, id: UUID | None = None) -> None:
        self.id = id or uuid4()
        self.username = ""
        self.encrypted_password = ""

    def get_masked_password(self) -> str:
        return self.MASK

    def update(self, username: str, password: str, cipher: CredentialCipher) -> None:
        self.username = username
        self.encrypted_password = cipher.encrypt(password)


class FixtureFile:
    MAX_SIZE_BYTES = limits.MAX_FIXTURE_SIZE_BYTES
    BLOCKED_EXTENSIONS = limits.BLOCKED_EXTENSIONS

    def __init__(
        self,
        file_name: str,
        size_bytes: int,
        storage_key: str | None = None,
        test: Test | None = None,
        id: UUID | None = None,
    ) -> None:
        self.id = id or uuid4()
        self.file_name = file_name
        self.size_bytes = size_bytes
        self.storage_key = storage_key
        self.test = test

    def validate(self) -> bool:
        return self.get_refusal_reason() is None

    def get_refusal_reason(self) -> str | None:
        name = self.file_name
        if not isinstance(name, str) or not name.strip() or len(name) > limits.FILE_NAME_MAX:
            return INVALID_FILE_NAME
        if not is_storable(name):
            return INVALID_FILE_NAME
        if "/" in name or "\\" in name or name in (".", ".."):
            return INVALID_FILE_NAME
        if PurePosixPath(name.lower()).suffix in self.BLOCKED_EXTENSIONS:
            return EXECUTABLE_FILE
        if self.size_bytes > self.MAX_SIZE_BYTES:
            return FILE_TOO_LARGE
        if self.size_bytes < 1:
            return EMPTY_FILE
        if self.test is not None:
            others = [f for f in self.test.fixture_files if f is not self]
            if any(f.file_name == name for f in others):
                return DUPLICATE_FILE_NAME
            if len(others) >= Test.MAX_FIXTURE_FILES:
                return FIXTURE_LIMIT
        return None


class Test:
    __test__ = False  # not a pytest test class

    MAX_PERSONAS = limits.MAX_PERSONAS_PER_TEST
    MAX_CHECKPOINTS = limits.MAX_CHECKPOINTS
    MAX_FIXTURE_FILES = limits.MAX_FIXTURE_FILES
    MAX_GENERATION_ATTEMPTS = 5000

    def __init__(
        self,
        name: object,
        target_url: object,
        project: Project | None = None,
        id: UUID | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.id = id or uuid4()
        self.created_at = created_at or datetime.now(UTC)
        self.updated_at = self.created_at
        self.name = name
        self.target_url = target_url
        self.goal: object = ""
        self.success_condition: object = ""
        self.viewport: object = Viewport.desktop  # SRS-FR-SET-29
        self.allowed_domains: list[str] = []
        self.extra_coverage = False  # SRS-FR-SET-40
        self.video_recording = False  # SRS-FR-REP-10
        self.project = project
        self.personas: list[Persona] = []
        self.checkpoints: list[Checkpoint] = []
        self.credentials: TestCredentials | None = None
        self.fixture_files: list[FixtureFile] = []
        self.has_running_execution = False  # no executions in the First Increment
        # SRS-FR-SET-39: on by default for local tests, off for other tests
        self.form_submission = self.is_local_test()

    # --- definition -----------------------------------------------------------------

    def validate(self) -> list[str]:
        errors: list[str] = []
        n = self.name
        if (
            not isinstance(n, str)
            or not n.strip()
            or len(n) > limits.TEST_NAME_MAX
            or not is_storable(n)
        ):
            errors.append("name")
        if not hosts.is_absolute_http_url(self.target_url):
            errors.append("targetUrl")
        if not _length_between(self.goal, limits.GOAL_MIN, limits.GOAL_MAX):
            errors.append("goal")
        if not _length_between(self.success_condition, limits.SUCCESS_MIN, limits.SUCCESS_MAX):
            errors.append("successCondition")
        if not isinstance(self.viewport, Viewport):
            errors.append("viewport")
        if len(self.checkpoints) > self.MAX_CHECKPOINTS or not all(
            c.validate() for c in self.checkpoints
        ):
            errors.append("checkpoints")
        if not 1 <= len(self.personas) <= self.MAX_PERSONAS:
            errors.append("personas")
        return errors

    def update(self, definition: TestDefinition) -> None:
        d = definition
        if d.name is not None:
            self.name = d.name.strip() if isinstance(d.name, str) else d.name
        if d.target_url is not None:
            self.target_url = (
                d.target_url.strip() if isinstance(d.target_url, str) else d.target_url
            )
        if d.goal is not None:
            self.goal = d.goal.strip() if isinstance(d.goal, str) else d.goal
        if d.success_condition is not None:
            sc = d.success_condition
            self.success_condition = sc.strip() if isinstance(sc, str) else sc
        if d.viewport is not None:
            self.viewport = parse_enum(Viewport, d.viewport)
        self.touch()

    def check_target_url(self, checker: TargetUrlChecker) -> TargetUrlCheckResult:
        return checker.check(str(self.target_url))

    def is_local_test(self) -> bool:
        return isinstance(self.target_url, str) and hosts.is_local_host(
            hosts.url_host(self.target_url)
        )

    def duplicate(self) -> Test:
        """A copy "<name> (copy)" without the login credentials (SRS-FR-SET-04).

        Fixture files are copied with an empty storage key; TestService copies their content
        so that the two tests never share a stored object.
        """
        suffix = " (copy)"
        copy = Test(
            str(self.name)[: limits.TEST_NAME_MAX - len(suffix)] + suffix,
            self.target_url,
            self.project,
        )
        copy.goal, copy.success_condition, copy.viewport = (
            self.goal,
            self.success_condition,
            self.viewport,
        )
        copy.form_submission = self.form_submission
        copy.extra_coverage, copy.video_recording = self.extra_coverage, self.video_recording
        copy.allowed_domains = list(self.allowed_domains)
        for p in self.personas:
            copy.add_persona(p)
        copy.checkpoints = [Checkpoint(c.description, c.order) for c in self.checkpoints]
        copy.fixture_files = [
            FixtureFile(f.file_name, f.size_bytes, None, copy) for f in self.fixture_files
        ]
        if self.project is not None:
            self.project.tests.append(copy)
        return copy

    def can_be_deleted(self) -> bool:
        return not self.has_running_execution  # SRS-FR-SET-04

    def delete(self) -> None:
        if not self.can_be_deleted():
            raise Refused("running_execution")
        for p in list(self.personas):
            self.remove_persona(p)
        if self.project is not None:
            self.project.remove_test(self)

    # --- personas (SRS-FR-SET-17, SET-20 to SET-22, PLT-28) ---------------------------

    def add_persona(self, persona: Persona) -> bool:
        if any(p.id == persona.id for p in self.personas):
            return False
        if len(self.personas) >= self.MAX_PERSONAS:
            return False
        self.personas.append(persona)
        if self not in persona.used_by:
            persona.used_by.append(self)
        return True

    def remove_persona(self, persona: Persona) -> None:
        self.personas = [p for p in self.personas if p.id != persona.id]
        persona.used_by = [t for t in persona.used_by if t is not self]

    def get_remaining_persona_slots(self) -> int:
        return self.MAX_PERSONAS - len(self.personas)

    def generate_personas(self, count: int, rng: random.Random | None = None) -> list[Persona]:
        remaining = self.get_remaining_persona_slots()
        if not isinstance(count, int) or count < 1 or count > remaining:
            raise Refused("too_many_to_generate", max_allowed=remaining)
        new = generate_distinct_personas(
            count, list(self.personas), rng, self.MAX_GENERATION_ATTEMPTS
        )
        for p in new:
            self.add_persona(p)
        return new

    # --- checkpoints (SRS-FR-SET-13, SET-14) ------------------------------------------

    def add_checkpoint(self, description: object) -> Checkpoint | None:
        """Returns the new checkpoint, or None when it is refused (limit or length)."""
        cp = Checkpoint(description, len(self.checkpoints) + 1)
        if len(self.checkpoints) >= self.MAX_CHECKPOINTS or not cp.validate():
            return None
        self.checkpoints.append(cp)
        return cp

    def move_checkpoint(self, checkpoint: Checkpoint, position: int) -> None:
        self.checkpoints.remove(checkpoint)
        index = max(0, min(len(self.checkpoints), position - 1))
        self.checkpoints.insert(index, checkpoint)
        self._renumber()

    def remove_checkpoint(self, checkpoint: Checkpoint) -> None:
        self.checkpoints.remove(checkpoint)
        self._renumber()

    def _renumber(self) -> None:
        for i, c in enumerate(self.checkpoints, start=1):
            c.order = i

    # --- login credentials (SRS-FR-SET-31, SET-32, SET-34, NFR-SEC-01) -----------------

    def set_credentials(self, username: str, password: str, cipher: CredentialCipher) -> None:
        creds = TestCredentials()
        creds.update(username, password, cipher)
        self.credentials = creds  # replaces earlier credentials

    def remove_credentials(self) -> None:
        self.credentials = None

    # --- allowed domains (SRS-FR-SET-35 to SET-38) --------------------------------------

    def add_allowed_domain(self, host: str) -> str | None:
        """None when the domain is added, otherwise the reason code (hosts.DOMAIN_REASONS)."""
        reason = hosts.allowed_domain_refusal(host)
        if reason:
            return reason
        h = host.strip().lower()
        target = self.get_target_domain()
        if h in self.allowed_domains or (target is not None and h == target):
            return hosts.ALREADY_ALLOWED
        self.allowed_domains.append(h)
        return None

    def remove_allowed_domain(self, host: str) -> None:
        h = host.strip().lower()
        self.allowed_domains = [d for d in self.allowed_domains if d != h]

    def is_domain_allowed(self, host: str) -> bool:
        target = self.get_target_domain()
        domains = ([target] if target else []) + self.allowed_domains
        return any(hosts.host_matches(host, d) for d in domains)

    def get_target_domain(self) -> str | None:
        return hosts.target_domain(self.target_url) if isinstance(self.target_url, str) else None

    # --- settings (SRS-FR-SET-39 to SET-41, REP-10) -------------------------------------

    def change_settings(
        self, form_submission: bool, extra_coverage: bool, video_recording: bool
    ) -> list[str]:
        self.form_submission = bool(form_submission)
        self.extra_coverage = bool(extra_coverage)
        self.video_recording = bool(video_recording)
        self.touch()
        notes = []
        if self.extra_coverage:
            notes.append(NOTE_EXTRA_COVERAGE)
        if self.video_recording:
            notes.append(NOTE_VIDEO)
        return notes

    # --- fixture files (SRS-FR-SET-42, SET-43) ------------------------------------------

    def add_fixture_file(self, file_name: str, size_bytes: int) -> FixtureFile:
        """Returns the file; it is added only when validate() is true."""
        file = FixtureFile(file_name, size_bytes, None, self)
        if file.validate():
            self.fixture_files.append(file)
        return file

    def remove_fixture_file(self, file: FixtureFile) -> None:
        self.fixture_files = [f for f in self.fixture_files if f is not file]

    def find_fixture_file(self, file_name: str) -> FixtureFile | None:
        return next((f for f in self.fixture_files if f.file_name == file_name), None)

    def touch(self) -> None:
        self.updated_at = datetime.now(UTC)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Test({self.name!r})"


def _length_between(value: object, low: int, high: int) -> bool:
    return (
        isinstance(value, str)
        and low <= len(value.strip())
        and len(value) <= high
        and is_storable(value)
    )


def generate_distinct_personas(
    count: int,
    existing: list[Persona],
    rng: random.Random | None = None,
    max_attempts: int = Test.MAX_GENERATION_ATTEMPTS,
) -> list[Persona]:
    """Generate ``count`` random personas that differ enough from each other and from
    ``existing`` (SRS-FR-SET-21). If no candidate fits after ``max_attempts`` draws, the
    candidate that differs from the most personas is taken, so generation always ends."""
    result: list[Persona] = []
    for _ in range(count):
        others = existing + result
        best, best_score = None, -1
        for _attempt in range(max_attempts):
            candidate = Persona.generate_random(rng)
            score = sum(candidate.differs_enough_from(q) for q in others)
            if score > best_score:
                best, best_score = candidate, score
            if score == len(others):
                break
        assert best is not None
        result.append(best)
    return result
