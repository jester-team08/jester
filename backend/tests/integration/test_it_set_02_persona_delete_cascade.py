"""SDD-IT-SET-02 Persona endpoint -> PostgreSQL (ON DELETE CASCADE)"""

import uuid

from it_support import count
from sqlalchemy import text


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


def test_using_tests_hides_the_private_tests_of_a_teammate(api, db) -> None:
    team_persona = api.get(f"/workspaces/{api.team_ws}/personas").json()[0]["id"]
    ids = {k: uuid.uuid4() for k in ("user", "ws", "project", "test")} | {"persona": team_persona}
    for sql in (
        "INSERT INTO user_account (user_id, email, name, password_hash) "
        "VALUES (:user, 'mate@x.test', 'Mate', 'x')",
        "INSERT INTO workspace VALUES (:ws, 'individual', :user, NULL, 100, now()::date)",
        "INSERT INTO project (project_id, workspace_id, name) VALUES (:project, :ws, 'P')",
        "INSERT INTO test (test_id, project_id, name, target_url, goal, success_condition, "
        "viewport) VALUES (:test, :project, 'Private test', 'https://mate.example', "
        "'Find the private page', 'The private page is shown', 'desktop')",
        "INSERT INTO test_persona VALUES (:test, :persona)",
    ):
        db.execute(text(sql), {k: v for k, v in ids.items() if f":{k}" in sql})
    db.commit()

    r = api.get(f"/personas/{team_persona}/using-tests")
    assert r.status_code == 200
    assert "Private test" not in [t["name"] for t in r.json()]
