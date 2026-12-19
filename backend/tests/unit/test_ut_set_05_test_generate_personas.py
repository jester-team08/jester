"""SDD-UT-SET-05 Test.generatePersonas(count) - FR-SET-20, FR-SET-21, FR-PLT-28"""

import itertools
import random

import pytest
from fakes import make_test

from app.domain.errors import Refused


def test_count_1_adds_one() -> None:
    test = make_test(personas=3)
    assert len(test.generate_personas(1, random.Random(1))) == 1
    assert len(test.personas) == 4


def test_count_3_differ_pairwise() -> None:
    test = make_test(personas=3)
    new = test.generate_personas(3, random.Random(2))
    assert len(new) == 3 and len(test.personas) == 6
    for a, b in itertools.combinations(new, 2):
        assert a.differs_enough_from(b)


def test_count_7_fills_the_test() -> None:
    test = make_test(personas=3)
    test.generate_personas(7, random.Random(3))
    assert len(test.personas) == 10


@pytest.mark.parametrize("count", [8, 0])
def test_over_the_limit_or_zero_is_refused(count: int) -> None:
    test = make_test(personas=3)
    with pytest.raises(Refused) as err:
        test.generate_personas(count, random.Random(4))
    assert err.value.max_allowed == 7
    assert len(test.personas) == 3
