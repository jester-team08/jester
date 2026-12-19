"""SDD-IT-SET-02 Persona endpoint -> PostgreSQL (ON DELETE CASCADE)"""

from it_support import count


def test_delete_careful_ayse(api, db) -> None:
    ayse = api.personas()["Careful Ayşe"]["id"]
    using = api.get(f"/personas/{ayse}/using-tests").json()
    assert [t["name"] for t in using] == ["Sign-up flow", "Checkout as guest"]
    others = count(
        db,
        "SELECT count(*) FROM test_persona tp JOIN test t USING (test_id) "
        "WHERE t.name IN ('Sign-up flow','Checkout as guest') AND tp.persona_id <> :p",
        p=ayse,
    )

    assert api.delete(f"/personas/{ayse}").status_code == 204

    assert count(db, "SELECT count(*) FROM persona WHERE persona_id = :p", p=ayse) == 0
    assert count(db, "SELECT count(*) FROM test_persona WHERE persona_id = :p", p=ayse) == 0
    assert (
        count(
            db,
            "SELECT count(*) FROM test_persona tp JOIN test t USING (test_id) "
            "WHERE t.name IN ('Sign-up flow','Checkout as guest')",
        )
        == others
    )
