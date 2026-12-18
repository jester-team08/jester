"""SDD-UT-SET-08 PersonaService.deletePersona(persona) - FR-SET-18"""

from fakes import InMemoryPersonaRepository, InMemoryTestRepository, make_persona, make_test

from app.domain.persona import PersonaLibrary
from app.services.persona_service import PersonaService


def test_removed_from_library_and_both_tests() -> None:
    tests = InMemoryTestRepository()
    personas = InMemoryPersonaRepository(tests)
    service = PersonaService(personas, tests)
    library = PersonaLibrary()
    ayse = make_persona("Careful Ayşe")
    ayse.save_to_library(library)
    personas.save(ayse)
    signup, checkout = (
        make_test(personas=1, name="Sign-up flow"),
        make_test(personas=2, name="Checkout as guest"),
    )
    for t in (signup, checkout):
        t.add_persona(ayse)
        tests.save(t)

    assert [t.name for t in service.get_using_tests(ayse)] == ["Sign-up flow", "Checkout as guest"]
    service.delete_persona(ayse)

    assert library.list_personas() == []
    assert personas.find_by_id(ayse.id) is None
    assert all(ayse.id not in [p.id for p in t.personas] for t in (signup, checkout))
    assert len(signup.personas) == 1 and len(checkout.personas) == 2
