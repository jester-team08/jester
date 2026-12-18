"""SDD-UT-SET-09 Test.validate() boundary values - FR-SET-01, FR-SET-11, FR-SET-12"""

import pytest
from fakes import make_test


@pytest.mark.parametrize(
    ("name", "expected"), [("A", []), ("A" * 80, []), ("A" * 81, ["name"]), ("", ["name"])]
)
def test_name(name: str, expected: list[str]) -> None:
    t = make_test()
    t.name = name
    assert t.validate() == expected


@pytest.mark.parametrize(("length", "valid"), [(9, False), (10, True), (500, True), (501, False)])
def test_goal(length: int, valid: bool) -> None:
    t = make_test()
    t.goal = "g" * length
    assert t.validate() == ([] if valid else ["goal"])


@pytest.mark.parametrize(("length", "valid"), [(9, False), (10, True), (300, True), (301, False)])
def test_success_condition(length: int, valid: bool) -> None:
    t = make_test()
    t.success_condition = "s" * length
    assert t.validate() == ([] if valid else ["successCondition"])


def test_no_persona() -> None:
    assert make_test(personas=0).validate() == ["personas"]
