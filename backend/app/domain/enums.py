"""Enumerations of SDD Figure 20. Literals are identifiers, as in the SDD."""

from enum import StrEnum


class Role(StrEnum):
    admin = "admin"
    member = "member"


class WorkspaceType(StrEnum):
    individual = "individual"
    team = "team"


class Viewport(StrEnum):
    mobile = "mobile"
    tablet = "tablet"
    desktop = "desktop"


class Gender(StrEnum):
    female = "female"
    male = "male"
    non_binary = "non_binary"
    prefer_not_to_say = "prefer_not_to_say"


class Device(StrEnum):
    phone = "phone"
    tablet = "tablet"
    laptop = "laptop"
    desktop = "desktop"


class TechFamiliarity(StrEnum):
    tech_native = "tech_native"
    experienced = "experienced"
    inexperienced = "inexperienced"


class PersonaSource(StrEnum):
    built = "built"
    generated = "generated"


class TargetCheckStatus(StrEnum):
    passed = "passed"
    warning = "warning"
    refused = "refused"


def parse_enum[E: StrEnum](enum: type[E], value: object) -> E | object:
    """Return the enum member for a valid value; keep an invalid value unchanged so that
    validate() can name the field (SRS-FR-SET-27)."""
    if isinstance(value, enum):
        return value
    if isinstance(value, str):
        try:
            return enum(value)
        except ValueError:
            return value
    return value
