"""SDD-UT-SET-13 Test.moveCheckpoint(checkpoint, position), removeCheckpoint()

Traces to FR-SET-13, FR-SET-14."""

from fakes import make_test


def test_move_and_remove_keep_order() -> None:
    t = make_test()
    a, b, c = (t.add_checkpoint(x) for x in "ABC")
    t.move_checkpoint(c, 1)
    assert [(x.description, x.order) for x in t.checkpoints] == [("C", 1), ("A", 2), ("B", 3)]
    t.remove_checkpoint(a)
    assert [(x.description, x.order) for x in t.checkpoints] == [("C", 1), ("B", 2)]
