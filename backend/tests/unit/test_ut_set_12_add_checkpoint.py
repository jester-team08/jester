"""SDD-UT-SET-12 Test.addCheckpoint(description), Checkpoint.validate() - FR-SET-13, FR-SET-01"""

import pytest
from fakes import make_test


@pytest.mark.parametrize("length", [1, 200])
def test_valid_lengths(length: int) -> None:
    t = make_test()
    cp = t.add_checkpoint("c" * length)
    assert cp is not None and cp.validate() is True and len(t.checkpoints) == 1


@pytest.mark.parametrize("text", ["c" * 201, ""])
def test_invalid_lengths(text: str) -> None:
    t = make_test()
    assert t.add_checkpoint(text) is None
    assert t.checkpoints == []


def test_fifth_added_sixth_refused() -> None:
    t = make_test()
    for i in range(4):
        t.add_checkpoint(f"Checkpoint {i}")
    assert t.add_checkpoint("Fifth") is not None and len(t.checkpoints) == 5
    assert t.add_checkpoint("Sixth") is None and len(t.checkpoints) == 5
