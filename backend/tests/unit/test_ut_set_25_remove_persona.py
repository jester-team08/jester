"""SDD-UT-SET-25 Test.removePersona(persona), getRemainingPersonaSlots() - FR-SET-17, FR-SET-22"""

from fakes import make_test

from app.domain.persona import PersonaLibrary


def test_remove_one_of_ten() -> None:
    t = make_test(personas=10)
    library = PersonaLibrary()
    p = t.personas[0]
    p.save_to_library(library)
    t.remove_persona(p)
    assert p.id not in [x.id for x in t.personas]
    assert t.get_remaining_persona_slots() == 1
    assert p in library.list_personas()
