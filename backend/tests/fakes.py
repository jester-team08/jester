"""Stubs and in-memory repositories for unit tests (SDD Section 2: no network, database or
object storage in a unit test)."""

from uuid import UUID

from app.domain.persona import Persona, PersonaLibrary
from app.domain.test import Test
from app.domain.types import PersonaAttributes, TargetUrlCheckResult, TestDefinition
from app.domain.workspace import Project


class InMemoryTestRepository:
    __test__ = False

    def __init__(self) -> None:
        self.tests: dict[UUID, Test] = {}
        self.saved: list[Test] = []
        self.deleted: list[Test] = []

    def find_by_id(self, id: UUID) -> Test | None:
        return self.tests.get(id)

    def find_by_project(self, project: Project) -> list[Test]:
        return [t for t in self.tests.values() if t.project is project]

    def save(self, test: Test) -> None:
        self.tests[test.id] = test
        self.saved.append(test)

    def delete(self, test: Test) -> None:
        self.tests.pop(test.id, None)
        self.deleted.append(test)


class InMemoryPersonaRepository:
    def __init__(self, tests: InMemoryTestRepository) -> None:
        self.personas: dict[UUID, Persona] = {}
        self.tests = tests

    def find_by_id(self, id: UUID) -> Persona | None:
        return self.personas.get(id)

    def find_tests_using(self, persona: Persona) -> list[Test]:
        return [t for t in self.tests.tests.values() if any(p.id == persona.id for p in t.personas)]

    def list_by_library(self, library: PersonaLibrary) -> list[Persona]:
        return [p for p in self.personas.values() if p.library is library]

    def save(self, persona: Persona) -> None:
        self.personas[persona.id] = persona

    def delete(self, persona: Persona) -> None:
        self.personas.pop(persona.id, None)


class StubCipher:
    def __init__(self) -> None:
        self.encrypted: list[str] = []

    def encrypt(self, plain_text: str) -> str:
        self.encrypted.append(plain_text)
        return f"enc({plain_text})"

    def decrypt(self, cipher_text: str) -> str:
        return cipher_text[4:-1]


class StubChecker:
    def __init__(self, result: TargetUrlCheckResult) -> None:
        self.result = result
        self.urls: list[str] = []

    def check(self, url: str) -> TargetUrlCheckResult:
        self.urls.append(url)
        return self.result


class RecordingFileStorage:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def put(self, key: str, content: bytes) -> None:
        self.calls.append(("put", key, len(content)))

    def delete(self, key: str) -> None:
        self.calls.append(("delete", key))

    def copy(self, source_key: str, target_key: str) -> None:
        self.calls.append(("copy", source_key, target_key))


def valid_attributes(**changes: object) -> PersonaAttributes:
    values = dict(
        name="Careful Ayşe",
        openness=40,
        conscientiousness=85,
        extraversion=30,
        agreeableness=60,
        neuroticism=65,
        age=34,
        gender="female",
        country="TR",
        occupation="Accountant",
        usual_device="laptop",
        tech_familiarity="experienced",
    )
    values.update(changes)
    return PersonaAttributes(**values)


def make_persona(name: str = "Careful Ayşe", **changes: object) -> Persona:
    p = Persona()
    p.update(valid_attributes(name=name, **changes))
    return p


def valid_definition(**changes: object) -> TestDefinition:
    values = dict(
        name="Sign-up flow",
        target_url="https://myapp.com/signup",
        goal="Create a new account with an email address",
        success_condition="The page shows the message Welcome to your account",
        viewport="desktop",
        checkpoints=[],
    )
    values.update(changes)
    return TestDefinition(**values)


def make_test(personas: int = 1, **changes: object) -> Test:
    project = Project("Default project")
    d = valid_definition(**changes)
    test = project.create_test(d.name, d.target_url)
    test.update(d)
    for i in range(personas):
        test.add_persona(make_persona(f"Persona {i + 1}"))
    return test
