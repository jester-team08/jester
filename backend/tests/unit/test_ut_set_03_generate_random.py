"""SDD-UT-SET-03 Persona.generateRandom() - FR-SET-21 (statistical, fixed seed)"""

import random
import statistics

from app.domain.enums import Gender, PersonaSource
from app.domain.persona import (
    FEMALE_FIRST_NAMES,
    MALE_FIRST_NAMES,
    MINOR_OCCUPATION,
    RANDOM_OCCUPATIONS,
    TRAITS,
    Persona,
)


def test_10000_random_personas() -> None:
    rng = random.Random(411)
    personas = [Persona.generate_random(rng) for _ in range(10_000)]
    for p in personas:
        assert p.validate() == []
        assert p.source == PersonaSource.generated
        assert p.library is None
    for trait in TRAITS:
        values = [getattr(p, trait) for p in personas]
        assert all(isinstance(v, int) and 0 <= v <= 100 for v in values)
        assert 49 <= statistics.mean(values) <= 51
        assert 18.5 <= statistics.pstdev(values) <= 20.5


def test_only_adults_get_a_job() -> None:
    rng = random.Random(18)
    personas = [Persona.generate_random(rng) for _ in range(10_000)]
    minors = [p for p in personas if p.age < 18]
    adults = [p for p in personas if p.age >= 18]
    assert {p.age for p in minors} == {13, 14, 15, 16, 17}
    assert 18 in {p.age for p in adults}
    assert all(p.occupation == MINOR_OCCUPATION for p in minors)
    assert all(p.occupation in RANDOM_OCCUPATIONS for p in adults)


def test_first_name_fits_the_gender() -> None:
    rng = random.Random(50)
    personas = [Persona.generate_random(rng) for _ in range(10_000)]
    first_names = {g: {p.name.split()[-1] for p in personas if p.gender == g} for g in Gender}
    assert not first_names[Gender.female] & set(MALE_FIRST_NAMES)
    assert not first_names[Gender.male] & set(FEMALE_FIRST_NAMES)
