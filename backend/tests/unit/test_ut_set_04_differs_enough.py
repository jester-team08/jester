"""SDD-UT-SET-04 Persona.differsEnoughFrom(other) - FR-SET-21"""

import pytest
from fakes import make_persona

from app.domain.persona import TRAITS


@pytest.mark.parametrize(
    ("differences", "expected"),
    [
        ((25, 25, 0, 0, 0), True),
        ((24, 30, 0, 0, 0), False),
        ((24, 24, 24, 24, 24), False),
        ((100, 0, 0, 0, 0), False),
        ((30, 40, 50, 0, 10), True),
    ],
)
def test_decision_table(differences: tuple[int, ...], expected: bool) -> None:
    a = make_persona(
        "A", openness=0, conscientiousness=0, extraversion=0, agreeableness=0, neuroticism=0
    )
    b = make_persona("B", **dict(zip(TRAITS, differences, strict=True)))
    assert a.differs_enough_from(b) is expected
    assert b.differs_enough_from(a) is expected
