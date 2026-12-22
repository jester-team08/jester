"""SDD-IT-SEC-02 All endpoints -> workspace access check - NFR-SEC-03"""

import uuid

import pytest
from sqlalchemy import text


@pytest.fixture
def stranger(db):
    """A second account with its own workspace, persona and test."""
    ids = {k: uuid.uuid4() for k in ("user", "ws", "lib", "project", "persona", "test")}
    db.execute(
        text(
            "INSERT INTO user_account (user_id, email, name, password_hash) "
            "VALUES (:user, 'stranger@x.test', 'Stranger', 'x')"
        ),
        ids,
    )
    db.execute(
        text("INSERT INTO workspace VALUES (:ws, 'individual', :user, NULL, 100, now()::date)"), ids
    )
    db.execute(text("INSERT INTO persona_library VALUES (:lib, :ws)"), ids)
    db.execute(
        text(
            "INSERT INTO project (project_id, workspace_id, name) "
            "VALUES (:project, :ws, 'Default project')"
        ),
        ids,
    )
    db.execute(
        text(
            "INSERT INTO persona (persona_id, library_id, name, openness, conscientiousness, "
            "extraversion, agreeableness, neuroticism, age, gender, country, occupation, "
            "usual_device, tech_familiarity, source) VALUES (:persona, :lib, 'Secret Sam', "
            "1, 2, 3, 4, 5, 40, 'male', 'TR', 'Spy', 'phone', 'experienced', 'built')"
        ),
        ids,
    )
    db.execute(
        text(
            "INSERT INTO test (test_id, project_id, name, target_url, goal, success_condition, "
            "viewport) VALUES (:test, :project, 'Secret test', 'https://secret.example', "
            "'Find the secret page', 'The secret page is shown', 'desktop')"
        ),
        ids,
    )
    db.execute(text("INSERT INTO test_persona VALUES (:test, :persona)"), ids)
    db.commit()
    return {k: str(v) for k, v in ids.items()}


def test_foreign_ids_answer_404(api, stranger) -> None:
    p, t, ws = stranger["persona"], stranger["test"], stranger["ws"]
    calls = [
        api.get(f"/personas/{p}"),
        api.put(f"/personas/{p}", json={"name": "Hacked"}),
        api.delete(f"/personas/{p}"),
        api.get(f"/personas/{p}/using-tests"),
        api.post(f"/personas/{p}/duplicate"),
        api.get(f"/tests/{t}"),
        api.put(f"/tests/{t}", json={"name": "Hacked"}),
        api.delete(f"/tests/{t}"),
        api.post(f"/tests/{t}/duplicate"),
        api.post(f"/tests/{t}/start"),
        api.put(f"/tests/{t}/credentials", json={"username": "a", "password": "b"}),
        api.get(f"/workspaces/{ws}/personas"),
        api.get(f"/workspaces/{ws}/tests"),
        api.post(f"/workspaces/{ws}/personas", json={"name": "x"}),
    ]
    assert [c.status_code for c in calls] == [404] * len(calls)
    assert all(c.json() == {"error": "not_found"} for c in calls)


def test_data_unchanged_and_lists_are_own(api, db, stranger) -> None:
    api.put(f"/tests/{stranger['test']}", json={"name": "Hacked"})
    db.rollback()
    assert (
        db.execute(
            text("SELECT name FROM test WHERE test_id = :t"), {"t": stranger["test"]}
        ).scalar()
        == "Secret test"
    )
    names = set(api.personas()) | {
        p["name"] for p in api.get(f"/workspaces/{api.team_ws}/personas").json()
    }
    assert "Secret Sam" not in names and "Secret test" not in api.tests()


def test_foreign_persona_id_in_a_test_definition(api, stranger) -> None:
    r = api.post(
        f"/workspaces/{api.my_ws}/tests",
        json=dict(
            name="x",
            targetUrl="https://myapp.com",
            goal="g" * 10,
            successCondition="s" * 10,
            personaIds=[stranger["persona"]],
        ),
    )
    assert r.status_code == 422 and r.json()["invalidFields"] == ["personas"]


OTHER_ACCOUNT = {"X-Demo-Account": "empty"}


def _generate(api) -> dict:
    r = api.post(f"/workspaces/{api.my_ws}/personas/generate", json={"count": 1})
    assert r.status_code == 201
    return r.json()[0]


def test_unsaved_generated_persona_only_for_its_account(api) -> None:
    """A generated persona is in no test yet: another account that knows the id gets 404."""
    persona = _generate(api)
    p = persona["id"]
    other_ws = api.get("/me", headers=OTHER_ACCOUNT).json()["workspaces"][0]["id"]
    calls = [
        api.get(f"/personas/{p}", headers=OTHER_ACCOUNT),
        api.put(f"/personas/{p}", json={"name": "Hacked"}, headers=OTHER_ACCOUNT),
        api.delete(f"/personas/{p}", headers=OTHER_ACCOUNT),
        api.get(f"/personas/{p}/using-tests", headers=OTHER_ACCOUNT),
        api.post(
            f"/personas/{p}/save-to-library", json={"workspaceId": other_ws}, headers=OTHER_ACCOUNT
        ),
    ]
    assert [c.status_code for c in calls] == [404] * len(calls)
    r = api.post(
        f"/workspaces/{other_ws}/personas/generate",
        json={"count": 1, "existingPersonaIds": [p]},
        headers=OTHER_ACCOUNT,
    )
    assert r.status_code == 422 and r.json()["invalidFields"] == ["personas"]

    # the account that generated it can still edit it, save it and use it in a new test
    body = {k: v for k, v in persona.items() if k not in ("id", "libraryId", "source")}
    r = api.put(f"/personas/{p}", json=body | {"name": "Renamed"})
    assert r.status_code == 200 and r.json()["name"] == "Renamed"
    assert [x["id"] for x in api.create_test(personaIds=[p])["personas"]] == [p]
    saved = _generate(api)["id"]
    r = api.post(f"/personas/{saved}/save-to-library", json={"workspaceId": api.my_ws})
    assert r.status_code == 200 and r.json()["libraryId"] is not None


def test_generated_persona_that_no_test_uses_any_more(api) -> None:
    keep = api.personas()["Quiet Leo"]["id"]
    test = api.create_test(personaIds=[keep])["id"]
    r = api.post(f"/tests/{test}/personas/generate", json={"count": 1})
    p = next(x["id"] for x in r.json() if x["id"] != keep)
    assert api.get(f"/personas/{p}").status_code == 200
    assert api.get(f"/personas/{p}", headers=OTHER_ACCOUNT).status_code == 404

    assert api.delete(f"/tests/{test}/personas/{p}").status_code == 200
    assert api.get(f"/personas/{p}", headers=OTHER_ACCOUNT).status_code == 404
