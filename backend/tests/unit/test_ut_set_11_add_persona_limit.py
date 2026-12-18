"""SDD-UT-SET-11 Test.addPersona(persona), getRemainingPersonaSlots() - FR-SET-17, FR-PLT-28"""

from fakes import make_persona, make_test


def test_remaining_slots_with_3() -> None:
    assert make_test(personas=3).get_remaining_persona_slots() == 7


def test_tenth_persona_is_added() -> None:
    t = make_test(personas=9)
    assert t.add_persona(make_persona("Tenth")) is True
    assert len(t.personas) == 10 and t.get_remaining_persona_slots() == 0


def test_eleventh_persona_is_refused() -> None:
    t = make_test(personas=10)
    assert t.add_persona(make_persona("Eleventh")) is False
    assert len(t.personas) == 10


def test_same_persona_twice() -> None:
    t = make_test(personas=1)
    assert t.add_persona(t.personas[0]) is False
    assert len(t.personas) == 1
