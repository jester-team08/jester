"""Errors that the services turn into the API error shapes (docs/api-contract.md)."""


class DomainError(Exception):
    pass


class ValidationFailed(DomainError):
    """One or more fields are invalid; ``fields`` names all of them at once (SRS-FR-SET-27)."""

    def __init__(self, fields: list[str]) -> None:
        super().__init__(", ".join(fields))
        self.fields = fields


class Refused(DomainError):
    """An action is refused for a rule, e.g. a limit. ``code`` is a stable identifier."""

    def __init__(self, code: str, max_allowed: int | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.max_allowed = max_allowed


class NotFound(DomainError):
    """Not found, or not accessible: both answer the same (SRS-NFR-SEC-03)."""
