"""PersonaService (SDD Figure 19; pseudocode of SDD Section 3.1)."""

import random
from dataclasses import fields

from app.domain import limits
from app.domain.enums import PersonaSource
from app.domain.errors import Refused, ValidationFailed
from app.domain.persona import Persona, PersonaLibrary
from app.domain.test import Test, generate_distinct_personas
from app.domain.types import PersonaAttributes
from app.domain.workspace import Workspace
from app.services.ports import PersonaRepository, TestRepository


class PersonaService:
    def __init__(self, persona_repository: PersonaRepository, test_repository: TestRepository):
        self.persona_repository = persona_repository
        self.test_repository = test_repository

    # UC-05 Manage Persona Library
    def list_personas(self, workspace: Workspace) -> list[Persona]:
        library = workspace.get_persona_library()
        library.personas = self.persona_repository.list_by_library(library)
        for p in library.personas:
            p.library = library
        return library.list_personas()  # an empty list gives UC05-S03

    # UC-09 Build Custom Persona
    def build_persona(self, library: PersonaLibrary, attributes: PersonaAttributes) -> Persona:
        persona = Persona(source=PersonaSource.built)
        # Changed from the imported build: a value that was not sent is named as invalid
        # (SRS-FR-SET-27). Before, the defaults of Persona (traits 50, age 30, TR) were saved.
        for f in fields(attributes):
            setattr(persona, f.name, None)
        persona.update(attributes)
        errors = persona.validate()
        if errors:
            raise ValidationFailed(errors)  # marked on the form (SRS-FR-SET-27)
        persona.save_to_library(library)
        self.persona_repository.save(persona)
        return persona

    def edit_persona(self, persona: Persona, attributes: PersonaAttributes) -> Persona:
        persona.update(attributes)
        errors = persona.validate()
        if errors:
            raise ValidationFailed(errors)
        self.persona_repository.save(persona)
        return persona

    def duplicate_persona(self, persona: Persona) -> Persona:
        copy = persona.duplicate()  # name + " (copy)"
        if persona.library is not None:
            copy.save_to_library(persona.library)
        self.persona_repository.save(copy)
        return copy

    def share_to_team(self, persona: Persona, team_library: PersonaLibrary) -> Persona:
        copy = persona.duplicate()
        copy.name = persona.name  # same values in the team library (SDD-UT-PLT-01)
        copy.save_to_library(team_library)
        self.persona_repository.save(copy)
        return copy

    def get_using_tests(self, persona: Persona) -> list[Test]:
        return self.persona_repository.find_tests_using(persona)

    def delete_persona(self, persona: Persona) -> None:
        """After the user confirms UC05-S05; executions keep their copies (SET-18)."""
        for test in self.persona_repository.find_tests_using(persona):
            test.remove_persona(persona)
            self.test_repository.save(test)
        if persona.library is not None:
            persona.library.remove_persona(persona)
        self.persona_repository.delete(persona)

    def save_to_library(self, persona: Persona, library: PersonaLibrary) -> Persona:
        """ "Save to library" on a generated persona card (UC10-S02).

        Changed from the imported build: a persona that is already in another library is
        refused. Before, a team persona was moved out of the team's library.
        """
        if persona.library is not None and persona.library.id != library.id:
            raise Refused("already_in_library")
        persona.save_to_library(library)
        self.persona_repository.save(persona)
        return persona

    # UC-10 for a test that is not saved yet; the ids are sent in TestDefinition.personaIds
    def generate_personas(
        self,
        count: int,
        remaining_slots: int,
        existing: list[Persona] | None = None,
        rng: random.Random | None = None,
    ) -> list[Persona]:
        remaining = max(0, min(remaining_slots, limits.MAX_PERSONAS_PER_TEST))
        if not isinstance(count, int) or count < 1 or count > remaining:
            raise Refused("too_many_to_generate", max_allowed=remaining)
        personas = generate_distinct_personas(count, list(existing or []), rng)
        for p in personas:
            self.persona_repository.save(p)  # kept without a library (SRS-FR-SET-22)
        return personas
