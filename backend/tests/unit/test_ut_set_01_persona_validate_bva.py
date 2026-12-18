"""SDD-UT-SET-01 Persona.validate() boundary values - FR-SET-23, FR-SET-25, FR-SET-27"""

import pytest
from fakes import make_persona

from app.domain.persona import TRAITS


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("A", []),
        ("A" * 40, []),
        ("", ["name"]),
        ("A" * 41, ["name"]),
    ],
)
def test_name_length(name: str, expected: list[str]) -> None:
    p = make_persona()
    p.name = name
    assert p.validate() == expected


@pytest.mark.parametrize("trait", TRAITS)
@pytest.mark.parametrize(
    ("value", "valid"), [(-1, False), (0, True), (100, True), (101, False), (50.5, False)]
)
def test_trait_range(trait: str, value: float, valid: bool) -> None:
    p = make_persona()
    setattr(p, trait, value)
    assert p.validate() == ([] if valid else [trait])


@pytest.mark.parametrize(("age", "valid"), [(12, False), (13, True), (90, True), (91, False)])
def test_age_range(age: int, valid: bool) -> None:
    p = make_persona(age=age)
    assert p.validate() == ([] if valid else ["age"])


@pytest.mark.parametrize(("length", "valid"), [(80, True), (81, False)])
def test_occupation_length(length: int, valid: bool) -> None:
    p = make_persona(occupation="x" * length)
    assert p.validate() == ([] if valid else ["occupation"])
