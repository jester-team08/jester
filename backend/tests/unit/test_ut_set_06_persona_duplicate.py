"""SDD-UT-SET-06 Persona.duplicate() - FR-SET-18"""

from fakes import make_persona


def test_copy_has_new_id_and_copy_name() -> None:
    ayse = make_persona("Careful Ayşe")
    copy = ayse.duplicate()
    assert copy.id != ayse.id
    assert copy.name == "Careful Ayşe (copy)"
    original, copied = ayse.attributes(), copy.attributes()
    original.name = copied.name = None
    assert original == copied


def test_copy_name_stays_within_40_characters() -> None:
    assert len(make_persona("x" * 40).duplicate().name) == 40
