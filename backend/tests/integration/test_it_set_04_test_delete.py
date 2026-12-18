"""SDD-IT-SET-04 Test endpoint -> PostgreSQL and FileStorage (delete)"""

from it_support import count

CHILDREN = (
    "test_checkpoint",
    "test_allowed_domain",
    "test_persona",
    "test_credentials",
    "fixture_file",
)


def test_delete_removes_child_rows_and_objects(api, db, storage) -> None:
    test = api.create_test(checkpoints=["The form is shown"])
    tid = test["id"]
    assert (
        api.post(f"/tests/{tid}/allowed-domains", json={"host": "auth.example.com"}).status_code
        == 201
    )
    assert (
        api.put(
            f"/tests/{tid}/credentials", json={"username": "tester", "password": "S3cret!pw"}
        ).status_code
        == 200
    )
    for name in ("a.pdf", "b.png"):
        assert (
            api.post(f"/tests/{tid}/fixture-files", files={"file": (name, b"x" * 100)}).status_code
            == 201
        )
    db.rollback()
    keys = [
        r[0]
        for r in db.execute(
            __import__("sqlalchemy").text(
                "SELECT storage_key FROM fixture_file WHERE test_id = :t"
            ),
            {"t": tid},
        )
    ]
    assert len(keys) == 2 and all(storage.exists(k) for k in keys)

    assert api.delete(f"/tests/{tid}").status_code == 204

    for table in CHILDREN:
        assert count(db, f"SELECT count(*) FROM {table} WHERE test_id = :t", t=tid) == 0
    assert not any(storage.exists(k) for k in keys)
