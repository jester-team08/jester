"""SDD-UT-SET-26 Persona.update(attributes), saveToLibrary(library) - FR-SET-18, FR-SET-22"""

import random

from app.domain.persona import Persona, PersonaLibrary
from app.domain.types import PersonaAttributes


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
