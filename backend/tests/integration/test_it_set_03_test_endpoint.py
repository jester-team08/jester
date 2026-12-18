"""SDD-IT-SET-03 Test endpoint -> TestService -> TestRepository -> PostgreSQL"""

from it_support import count


def test_create_edit_read(api, db) -> None:
    p = api.personas()
    ids = [p[n]["id"] for n in ("Quiet Leo", "Busy Lena", "Hasty Emre")]
    test = api.create_test(checkpoints=["A is shown", "B is shown", "C is shown"], personaIds=ids)
    project = count(
        db,
        "SELECT count(*) FROM test t JOIN project p USING (project_id) "
        "WHERE t.test_id = :t AND p.name = 'Default project'",
        t=test["id"],
    )
    assert project == 1
    rows = db.execute(
        __import__("sqlalchemy").text(
            "SELECT position, description FROM test_checkpoint WHERE test_id = :t ORDER BY position"
        ),
        {"t": test["id"]},
    ).all()
    assert [tuple(r) for r in rows] == [(1, "A is shown"), (2, "B is shown"), (3, "C is shown")]
    assert count(db, "SELECT count(*) FROM test_persona WHERE test_id = :t", t=test["id"]) == 3

    body = {
        k: test[k] for k in ("name", "targetUrl", "successCondition", "viewport", "checkpoints")
    }
    body |= {"goal": "A new goal of twenty", "personaIds": ids}
    assert api.put(f"/tests/{test['id']}", json=body).status_code == 200
    assert api.get(f"/tests/{test['id']}").json()["goal"] == "A new goal of twenty"


def test_invalid_fields_are_named(api) -> None:
    r = api.post(
        f"/workspaces/{api.my_ws}/tests",
        json=dict(
            name="Sign-up flow 2",
            targetUrl="myapp.com",
            goal="Sign up",
            successCondition="The page shows Welcome",
            personaIds=[api.personas()["Quiet Leo"]["id"]],
        ),
    )
    assert r.status_code == 422 and r.json()["invalidFields"] == ["targetUrl", "goal"]
