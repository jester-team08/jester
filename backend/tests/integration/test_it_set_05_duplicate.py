"""SDD-IT-SET-05 Duplicate endpoint -> PostgreSQL"""

from it_support import count


def test_copy_without_credentials(api, db) -> None:
    original = api.tests()["Sign-up flow"]["id"]
    r = api.post(f"/tests/{original}/duplicate")
    assert r.status_code == 201
    copy = r.json()
    assert copy["name"] == "Sign-up flow (copy)" and copy["credentials"] is None
    for table in ("test_checkpoint", "test_allowed_domain", "test_persona"):
        assert (
            count(db, f"SELECT count(*) FROM {table} WHERE test_id = :t", t=copy["id"])
            == count(db, f"SELECT count(*) FROM {table} WHERE test_id = :t", t=original)
            > 0
        )
    assert count(db, "SELECT count(*) FROM test_credentials WHERE test_id = :t", t=copy["id"]) == 0
