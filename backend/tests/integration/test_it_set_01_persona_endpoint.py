"""SDD-IT-SET-01 Persona endpoint -> PersonaService -> PersonaRepository -> PostgreSQL"""

from it_support import count

VALID = dict(
    name="Busy Deniz",
    openness=30,
    conscientiousness=80,
    extraversion=50,
    agreeableness=60,
    neuroticism=20,
    age=34,
    gender="female",
    country="TR",
    occupation="Nurse",
    usualDevice="phone",
    techFamiliarity="inexperienced",
)


def test_valid_then_invalid_persona(api, db) -> None:
    before = count(db, "SELECT count(*) FROM persona")
    r = api.post(f"/workspaces/{api.my_ws}/personas", json=VALID)
    assert r.status_code == 201
    lib = count(
        db,
        "SELECT count(*) FROM persona p JOIN persona_library l USING (library_id) "
        "WHERE p.persona_id = :id AND l.workspace_id = :ws",
        id=r.json()["id"],
        ws=api.my_ws,
    )
    assert lib == 1

    bad = dict(VALID, name="", openness=120, age=9)
    r = api.post(f"/workspaces/{api.my_ws}/personas", json=bad)
    assert r.status_code == 422
    assert r.json() == {"error": "validation", "invalidFields": ["name", "openness", "age"]}
    assert count(db, "SELECT count(*) FROM persona") == before + 1


def test_type_errors_use_the_same_shape(api) -> None:
    r = api.post(f"/workspaces/{api.my_ws}/personas", json=dict(VALID, name=7))
    assert r.status_code == 422 and r.json()["invalidFields"] == ["name"]
    r = api.post(f"/workspaces/{api.my_ws}/personas", json=dict(VALID, openness=50.5))
    assert r.status_code == 422 and r.json()["invalidFields"] == ["openness"]
