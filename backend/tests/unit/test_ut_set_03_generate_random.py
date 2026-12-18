"""SDD-UT-SET-03 Persona.generateRandom() - FR-SET-21 (statistical, fixed seed)"""

import random
import statistics

from app.domain.enums import PersonaSource
from app.domain.persona import TRAITS, Persona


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
