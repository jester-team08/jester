"""SDD-UT-SET-26 Persona.update(attributes), saveToLibrary(library) - FR-SET-18, FR-SET-22"""

import random

import pytest
from fakes import InMemoryPersonaRepository, InMemoryTestRepository, make_persona

from app.domain.errors import Refused
from app.domain.persona import Persona, PersonaLibrary
from app.domain.types import PersonaAttributes
from app.services.persona_service import PersonaService


def test_update_then_save_to_library() -> None:
    p = Persona.generate_random(random.Random(7))
    before = p.attributes()
    p.update(PersonaAttributes(name="Calm Ece", openness=10))
    after = p.attributes()
    assert (after.name, after.openness) == ("Calm Ece", 10)
    before.name = after.name
    before.openness = after.openness
    assert before == after

    library = PersonaLibrary()
    p.save_to_library(library)
    assert p.library is library and p in library.list_personas()


def test_persona_of_another_library_is_not_moved() -> None:
    tests = InMemoryTestRepository()
    service = PersonaService(InMemoryPersonaRepository(tests), tests)
    mine, team = PersonaLibrary(), PersonaLibrary()
    p = make_persona("Team Tom")
    p.save_to_library(team)
    with pytest.raises(Refused) as err:
        service.save_to_library(p, mine)
    assert err.value.code == "already_in_library"
    assert p in team.list_personas() and mine.is_empty()
    assert service.save_to_library(p, team) is p  # saving again in the same library is fine
