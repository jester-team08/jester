"""Persona and PersonaLibrary (SDD Figure 18)."""

from __future__ import annotations

import random
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

import pycountry

from app.domain import limits
from app.domain.enums import Device, Gender, PersonaSource, TechFamiliarity, parse_enum
from app.domain.text import is_storable
from app.domain.types import PersonaAttributes

if TYPE_CHECKING:
    from app.domain.test import Test

TRAITS = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")

COUNTRY_CODES: tuple[str, ...] = tuple(sorted(c.alpha_2 for c in pycountry.countries))
_COUNTRY_SET = frozenset(COUNTRY_CODES)

# Values for random personas (SRS-FR-SET-21). Occupation is free text, so random personas
# draw it from this list; every other attribute is drawn from its allowed values.
# Changed from the imported build: only personas aged 18 or over get a job from the list, a
# younger one is a "Student" (before, a 16-year-old could be a dentist).
RANDOM_OCCUPATIONS = (
    "Accountant",
    "Architect",
    "Barista",
    "Bus driver",
    "Chef",
    "Civil engineer",
    "Customer support agent",
    "Dentist",
    "Designer",
    "Electrician",
    "Farmer",
    "Graphic designer",
    "Hairdresser",
    "Journalist",
    "Lawyer",
    "Librarian",
    "Mechanic",
    "Nurse",
    "Pharmacist",
    "Photographer",
    "Pilot",
    "Police officer",
    "Real estate agent",
    "Retired teacher",
    "Sales manager",
    "Shop owner",
    "Software developer",
    "University student",
    "Waiter",
)
MINOR_OCCUPATION = "Student"
# Changed from the imported build: first names are grouped by gender, so that a random persona
# is not shown as, for example, "Careful Kemal, female".
FEMALE_FIRST_NAMES = (
    "Ada",
    "Ayşe",
    "Ece",
    "Elif",
    "Eva",
    "Lena",
    "Lina",
    "Maria",
    "Mia",
    "Nora",
    "Selin",
    "Sofia",
    "Zeynep",
    "Zoe",
)
MALE_FIRST_NAMES = (
    "Ahmet",
    "Can",
    "Cem",
    "Emre",
    "Hakan",
    "Ivan",
    "Kemal",
    "Leo",
    "Mert",
    "Murat",
    "Oscar",
    "Tom",
    "Yusuf",
)
NEUTRAL_FIRST_NAMES = (
    "Alex",
    "Deniz",
    "Derya",
)
RANDOM_FIRST_NAMES: dict[Gender, tuple[str, ...]] = {
    Gender.female: FEMALE_FIRST_NAMES + NEUTRAL_FIRST_NAMES,
    Gender.male: MALE_FIRST_NAMES + NEUTRAL_FIRST_NAMES,
    Gender.non_binary: FEMALE_FIRST_NAMES + MALE_FIRST_NAMES + NEUTRAL_FIRST_NAMES,
    Gender.prefer_not_to_say: FEMALE_FIRST_NAMES + MALE_FIRST_NAMES + NEUTRAL_FIRST_NAMES,
}
# Name prefix from the trait that is furthest from the mean: (low word, high word)
_TRAIT_WORDS = {
    "openness": ("Cautious", "Curious"),
    "conscientiousness": ("Hasty", "Careful"),
    "extraversion": ("Quiet", "Chatty"),
    "agreeableness": ("Critical", "Patient"),
    "neuroticism": ("Calm", "Anxious"),
}

_rng = random.Random()


def _is_whole_number(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _normalize_number(value: object) -> object:
    """JSON numbers like 70.0 become 70; 50.5 stays and is refused by validate()."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


class PersonaLibrary:
    def __init__(self, id: UUID | None = None, workspace: object | None = None) -> None:
        self.id = id or uuid4()
        self.workspace = workspace
        self.personas: list[Persona] = []

    def list_personas(self) -> list[Persona]:
        return list(self.personas)

    def is_empty(self) -> bool:
        return not self.personas

    def add_persona(self, persona: Persona) -> None:
        if all(p.id != persona.id for p in self.personas):
            self.personas.append(persona)
        persona.library = self

    def remove_persona(self, persona: Persona) -> None:
        self.personas = [p for p in self.personas if p.id != persona.id]
        if persona.library is self:
            persona.library = None


class Persona:
    MAX_NAME_LENGTH = limits.PERSONA_NAME_MAX

    def __init__(
        self,
        source: PersonaSource = PersonaSource.built,
        id: UUID | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.id = id or uuid4()
        self.created_at = created_at or datetime.now(UTC)
        self.source = source
        self.name: object = ""
        self.openness: object = 50
        self.conscientiousness: object = 50
        self.extraversion: object = 50
        self.agreeableness: object = 50
        self.neuroticism: object = 50
        self.age: object = 30
        self.gender: object = Gender.prefer_not_to_say
        self.country: object = "TR"
        self.occupation: object = ""
        self.usual_device: object = Device.laptop
        self.tech_familiarity: object = TechFamiliarity.experienced
        self.library: PersonaLibrary | None = None
        self.used_by: list[Test] = []

    # --- SDD operations -------------------------------------------------------------

    @classmethod
    def generate_random(cls, rng: random.Random | None = None) -> Persona:
        """SRS-FR-SET-21: each OCEAN value from N(50, 20), rounded and clipped to 0-100;
        every other attribute at random from its allowed values. A persona under 18 gets no
        job: its occupation is "Student"."""
        r = rng or _rng
        p = cls(source=PersonaSource.generated)
        for trait in TRAITS:
            value = round(r.gauss(limits.OCEAN_MEAN, limits.OCEAN_SD))
            setattr(p, trait, max(limits.TRAIT_MIN, min(limits.TRAIT_MAX, value)))
        p.age = r.randint(limits.AGE_MIN, limits.AGE_MAX)
        p.gender = r.choice(list(Gender))
        p.country = r.choice(COUNTRY_CODES)
        p.occupation = (
            r.choice(RANDOM_OCCUPATIONS) if p.age >= limits.WORKING_AGE_MIN else MINOR_OCCUPATION
        )
        p.usual_device = r.choice(list(Device))
        p.tech_familiarity = r.choice(list(TechFamiliarity))
        p.name = p._random_name(r)
        return p

    def validate(self) -> list[str]:
        """Names of all invalid fields at once (SRS-FR-SET-27), in API field names."""
        errors: list[str] = []
        name = self.name
        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name) > self.MAX_NAME_LENGTH
            or not is_storable(name)
        ):
            errors.append("name")
        for trait in TRAITS:
            v = getattr(self, trait)
            if not _is_whole_number(v) or not limits.TRAIT_MIN <= v <= limits.TRAIT_MAX:
                errors.append(trait)
        if not _is_whole_number(self.age) or not limits.AGE_MIN <= self.age <= limits.AGE_MAX:
            errors.append("age")
        if not isinstance(self.gender, Gender):
            errors.append("gender")
        if not isinstance(self.country, str) or self.country not in _COUNTRY_SET:
            errors.append("country")
        occ = self.occupation
        if (
            not isinstance(occ, str)
            or not occ.strip()
            or len(occ) > limits.OCCUPATION_MAX
            or not is_storable(occ)
        ):
            errors.append("occupation")
        if not isinstance(self.usual_device, Device):
            errors.append("usualDevice")
        if not isinstance(self.tech_familiarity, TechFamiliarity):
            errors.append("techFamiliarity")
        return errors

    def update(self, attributes: PersonaAttributes) -> None:
        """Copy the values of the form. ``None`` means "not sent" and keeps the old value."""
        a = attributes
        if a.name is not None:
            self.name = a.name.strip() if isinstance(a.name, str) else a.name
        for trait in TRAITS:
            v = getattr(a, trait)
            if v is not None:
                setattr(self, trait, _normalize_number(v))
        if a.age is not None:
            self.age = _normalize_number(a.age)
        if a.gender is not None:
            self.gender = parse_enum(Gender, a.gender)
        if a.country is not None:
            self.country = a.country.strip().upper() if isinstance(a.country, str) else a.country
        if a.occupation is not None:
            self.occupation = (
                a.occupation.strip() if isinstance(a.occupation, str) else a.occupation
            )
        if a.usual_device is not None:
            self.usual_device = parse_enum(Device, a.usual_device)
        if a.tech_familiarity is not None:
            self.tech_familiarity = parse_enum(TechFamiliarity, a.tech_familiarity)

    def duplicate(self) -> Persona:
        """A copy named "<name> (copy)" with the same values (SRS-FR-SET-18)."""
        copy = Persona(source=self.source)
        for field in (
            "openness",
            "conscientiousness",
            "extraversion",
            "agreeableness",
            "neuroticism",
            "age",
            "gender",
            "country",
            "occupation",
            "usual_device",
            "tech_familiarity",
        ):
            setattr(copy, field, getattr(self, field))
        suffix = " (copy)"
        base = str(self.name)[: self.MAX_NAME_LENGTH - len(suffix)]
        copy.name = base + suffix
        return copy

    def get_using_tests(self) -> list[Test]:
        return list(self.used_by)

    def save_to_library(self, library: PersonaLibrary) -> None:
        if self.library is library:
            return
        if self.library is not None:
            self.library.remove_persona(self)
        library.add_persona(self)

    def differs_enough_from(self, other: Persona) -> bool:
        """At least 25 points on at least two traits (SRS-FR-SET-21)."""
        different = sum(
            1
            for t in TRAITS
            if abs(int(getattr(self, t)) - int(getattr(other, t))) >= limits.MIN_TRAIT_DIFFERENCE
        )
        return different >= limits.MIN_DIFFERENT_TRAITS

    # --- helpers --------------------------------------------------------------------

    def attributes(self) -> PersonaAttributes:
        return PersonaAttributes(
            name=self.name,
            openness=self.openness,
            conscientiousness=self.conscientiousness,
            extraversion=self.extraversion,
            agreeableness=self.agreeableness,
            neuroticism=self.neuroticism,
            age=self.age,
            gender=self.gender,
            country=self.country,
            occupation=self.occupation,
            usual_device=self.usual_device,
            tech_familiarity=self.tech_familiarity,
        )

    def _random_name(self, r: random.Random) -> str:
        trait = max(TRAITS, key=lambda t: abs(int(getattr(self, t)) - limits.OCEAN_MEAN))
        low, high = _TRAIT_WORDS[trait]
        word = high if int(getattr(self, trait)) >= limits.OCEAN_MEAN else low
        names = RANDOM_FIRST_NAMES[Gender(str(self.gender))]
        return f"{word} {r.choice(names)}"

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Persona({self.name!r})"
