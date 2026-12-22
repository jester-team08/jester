"""Text that the database can store."""


def is_storable(value: str) -> bool:
    """False for a null character or half of a surrogate pair: PostgreSQL refuses both, so
    validate() names the field instead of the request ending in an internal error."""
    if "\x00" in value:
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True
