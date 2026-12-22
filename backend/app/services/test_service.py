"""TestService (SDD Figure 19; pseudocode of SDD Section 3.1)."""

import random
from uuid import uuid4

from app.domain import hosts, limits
from app.domain.enums import TargetCheckStatus
from app.domain.errors import Refused, ValidationFailed
from app.domain.persona import Persona
from app.domain.test import CredentialCipher, FixtureFile, TargetUrlChecker, Test
from app.domain.text import is_storable
from app.domain.types import TargetUrlCheckResult, TestDefinition
from app.domain.workspace import Project
from app.services.ports import FileStorage, PersonaRepository, TestRepository


class TestService:
    __test__ = False  # not a pytest test class

    def __init__(
        self,
        test_repository: TestRepository,
        persona_repository: PersonaRepository,
        file_storage: FileStorage,
        cipher: CredentialCipher,
        url_checker: TargetUrlChecker,
        trusted_hosts: list[str] | None = None,
    ) -> None:
        self.test_repository = test_repository
        self.persona_repository = persona_repository
        self.file_storage = file_storage
        self.cipher = cipher
        self.url_checker = url_checker
        # e.g. the test web server TS on localhost in the local setup (TRUSTED_TARGET_HOSTS)
        self.trusted_hosts = {h.lower() for h in (trusted_hosts or [])}

    # UC-07 Create Test
    def create_test(
        self, project: Project, definition: TestDefinition, personas: list[Persona]
    ) -> Test:
        test = project.create_test(definition.name, definition.target_url)
        try:
            self._apply_definition(test, definition, personas)
        except ValidationFailed:
            project.remove_test(test)
            raise
        test.form_submission = test.is_local_test()  # SRS-FR-SET-39 default
        self.test_repository.save(test)
        return test  # "Test saved" (UC07-S05)

    # UC-27 Manage Saved Tests
    def edit_test(self, test: Test, definition: TestDefinition, personas: list[Persona]) -> Test:
        self._apply_definition(test, definition, personas)  # same checks as createTest
        self.test_repository.save(test)
        return test

    def _apply_definition(
        self, test: Test, definition: TestDefinition, personas: list[Persona]
    ) -> None:
        test.update(definition)  # name, target URL, goal, success condition, viewport
        errors: list[str] = []
        test.checkpoints = []
        if not isinstance(definition.checkpoints, list):
            errors.append("checkpoints")
        else:
            for d in definition.checkpoints:  # at most 5 (SRS-FR-SET-13)
                if test.add_checkpoint(d) is None and "checkpoints" not in errors:
                    errors.append("checkpoints")
        for p in list(test.personas):
            test.remove_persona(p)
        too_many = False
        for p in personas:  # 1 to 10 (SRS-FR-PLT-28)
            if not test.add_persona(p):
                too_many = too_many or len(test.personas) >= Test.MAX_PERSONAS
        errors += [e for e in test.validate() if e not in errors]
        if too_many and "personas" not in errors:
            errors.append("personas")
        if errors:
            raise ValidationFailed(errors)

    def duplicate_test(self, test: Test) -> Test:
        copy = test.duplicate()  # UC27-S05, without credentials
        for f in copy.fixture_files:
            source = test.find_fixture_file(f.file_name)
            f.storage_key = self._storage_key(copy, f.file_name)
            if source is not None and source.storage_key:
                self.file_storage.copy(source.storage_key, f.storage_key)
        self.test_repository.save(copy)
        return copy

    def delete_test(self, test: Test) -> None:
        """After the user confirms UC27-S06."""
        if not test.can_be_deleted():
            raise Refused("running_execution")
        for file in test.fixture_files:
            if file.storage_key:
                self.file_storage.delete(file.storage_key)
        test.delete()
        self.test_repository.delete(test)

    # UC-08 Select Personas
    def set_personas(self, test: Test, personas: list[Persona]) -> Test:
        if len({p.id for p in personas}) > Test.MAX_PERSONAS:
            raise Refused("persona_limit", max_allowed=Test.MAX_PERSONAS)
        for p in list(test.personas):
            test.remove_persona(p)
        for p in personas:
            if not test.add_persona(p) and len(test.personas) >= Test.MAX_PERSONAS:
                raise Refused("persona_limit", max_allowed=Test.MAX_PERSONAS)
        self.test_repository.save(test)
        return test

    # UC-10 Generate Random Personas, for a saved test
    def generate_personas(
        self, test: Test, count: int, rng: random.Random | None = None
    ) -> list[Persona]:
        personas = test.generate_personas(count, rng)  # refused over the limit (UC10-S03)
        self.test_repository.save(test)
        return personas

    def remove_persona(self, test: Test, persona: Persona) -> Test:
        test.remove_persona(persona)
        self.test_repository.save(test)
        return test

    # Login credentials (SRS-FR-SET-31, SET-32, SET-34, NFR-SEC-01)
    def set_credentials(self, test: Test, username: object, password: object) -> Test:
        errors = []
        if (
            not isinstance(username, str)
            or not username.strip()
            or len(username) > limits.USERNAME_MAX
            or not is_storable(username)
        ):
            errors.append("username")
        if not isinstance(password, str) or not password or not is_storable(password):
            errors.append("password")
        if errors:
            raise ValidationFailed(errors)
        assert isinstance(username, str) and isinstance(password, str)
        test.set_credentials(username.strip(), password, self.cipher)  # stored encrypted
        self.test_repository.save(test)
        return test

    def remove_credentials(self, test: Test) -> Test:
        test.remove_credentials()
        self.test_repository.save(test)
        return test

    # Allowed domains (SRS-FR-SET-35 to SET-38)
    def add_allowed_domain(self, test: Test, host: object) -> str | None:
        if not isinstance(host, str):
            return hosts.INVALID_HOST
        reason = test.add_allowed_domain(host)
        if reason is None:
            self.test_repository.save(test)
        return reason

    def remove_allowed_domain(self, test: Test, host: str) -> Test:
        test.remove_allowed_domain(host)
        self.test_repository.save(test)
        return test

    # Settings (SRS-FR-SET-39 to SET-41, REP-10)
    def change_settings(
        self, test: Test, form_submission: bool, extra_coverage: bool, video_recording: bool
    ) -> list[str]:
        notes = test.change_settings(form_submission, extra_coverage, video_recording)
        self.test_repository.save(test)
        return notes

    # Fixture files (SRS-FR-SET-42, SET-43)
    def attach_fixture_file(self, test: Test, file_name: str, content: bytes) -> FixtureFile:
        file = test.add_fixture_file(file_name, len(content))
        if not file.validate():
            raise Refused(file.get_refusal_reason() or "invalid_file")
        file.storage_key = self._storage_key(test, file_name)
        self.file_storage.put(file.storage_key, content)
        self.test_repository.save(test)
        return file

    def remove_fixture_file(self, test: Test, file: FixtureFile) -> None:
        test.remove_fixture_file(file)
        if file.storage_key:
            self.file_storage.delete(file.storage_key)
        self.test_repository.save(test)

    # UC07-S06 to S08: Start test performs only the target URL check
    def start_test(self, test: Test) -> TargetUrlCheckResult:
        host = (hosts.url_host(str(test.target_url)) or "").lower()
        if test.is_local_test() and host not in self.trusted_hosts:
            # local tests start through the CLI tunnel in a later increment (SRS-FR-SET-07)
            return TargetUrlCheckResult(TargetCheckStatus.refused, None, "local_test")
        return test.check_target_url(self.url_checker)  # passed, warning (400-499) or refused

    @staticmethod
    def _storage_key(test: Test, file_name: str) -> str:
        return f"fixtures/{test.id}/{uuid4().hex}/{file_name}"
