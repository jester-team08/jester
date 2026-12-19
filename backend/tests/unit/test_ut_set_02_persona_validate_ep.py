"""SDD-UT-SET-02 Persona.validate() equivalence classes - FR-SET-25, FR-SET-26, FR-SET-27"""

import pytest
from fakes import (
    InMemoryPersonaRepository,
    InMemoryTestRepository,
    make_persona,
    valid_attributes,
)

from app.domain.errors import ValidationFailed
from app.domain.persona import Persona, PersonaLibrary
from app.domain.types import PersonaAttributes
from app.services.persona_service import PersonaService


@pytest.mark.parametrize(("country", "expected"), [("TR", []), ("XX", ["country"])])
def test_country_iso_3166(country: str, expected: list[str]) -> None:
    assert make_persona(country=country).validate() == expected


@pytest.mark.parametrize(
    ("field", "api_field"),
    [
        ("gender", "gender"),
        ("usual_device", "usualDevice"),
        ("tech_familiarity", "techFamiliarity"),
    ],
)
def test_enumeration_fields(field: str, api_field: str) -> None:
    p = make_persona(**{field: "robot"})
    assert p.validate() == [api_field]


def test_all_invalid_fields_named_at_once_uc09_s03() -> None:
    p = Persona()
    p.update(valid_attributes(name="", openness=120, age=9))
    assert p.validate() == ["name", "openness", "age"]


def test_values_that_were_not_sent_are_named() -> None:
    tests = InMemoryTestRepository()
    service = PersonaService(InMemoryPersonaRepository(tests), tests)
    library = PersonaLibrary()
    with pytest.raises(ValidationFailed) as err:
        service.build_persona(library, PersonaAttributes(name="Busy Deniz", occupation="Nurse"))
    assert err.value.fields == [
        "openness",
        "conscientiousness",
        "extraversion",
        "agreeableness",
        "neuroticism",
        "age",
        "gender",
        "country",
        "usualDevice",
        "techFamiliarity",
    ]
    assert library.is_empty()
