"""SDD-UT-SET-07 PersonaLibrary.isEmpty(), addPersona(), removePersona(), listPersonas()"""

from fakes import make_persona

from app.domain.persona import PersonaLibrary


def test_library_operations() -> None:
    library = PersonaLibrary()
    assert library.is_empty() is True
    p = make_persona()
    library.add_persona(p)
    assert library.list_personas() == [p]
    assert library.is_empty() is False
    library.remove_persona(p)
    assert library.list_personas() == []
