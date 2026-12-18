"""SDD-UT-SET-24 Test.update(definition), validate() - FR-SET-03"""

import pytest
from fakes import (
    InMemoryPersonaRepository,
    InMemoryTestRepository,
    RecordingFileStorage,
    StubChecker,
    StubCipher,
    make_test,
    valid_definition,
)

from app.domain.errors import ValidationFailed
from app.domain.types import TargetUrlCheckResult
from app.services.test_service import TestService


def test_goal_replaced_others_unchanged() -> None:
    t = make_test()
    before = (t.name, t.target_url, t.success_condition, t.viewport)
    t.update(valid_definition(goal="g" * 20))
    assert t.goal == "g" * 20 and t.validate() == []
    assert (t.name, t.target_url, t.success_condition, t.viewport) == before


def test_invalid_goal_is_not_saved() -> None:
    tests = InMemoryTestRepository()
    service = TestService(
        tests,
        InMemoryPersonaRepository(tests),
        RecordingFileStorage(),
        StubCipher(),
        StubChecker(TargetUrlCheckResult("passed")),
    )
    t = make_test()
    with pytest.raises(ValidationFailed) as err:
        service.edit_test(t, valid_definition(goal="Sign up"), list(t.personas))
    assert err.value.fields == ["goal"]
    assert tests.saved == []
