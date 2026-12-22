"""SDD-IT-SET-09 Web interface API client -> REST API (contract)

The CI contract job regenerates contract/openapi.json and frontend/lib/api/schema.d.ts and
fails on a difference; the frontend job compiles the web interface against the generated
types. This test checks the first half locally.
"""

import json
from pathlib import Path

import pytest

from app.main import app

CONTRACT = Path(__file__).resolve().parents[3] / "contract" / "openapi.json"


def test_committed_contract_matches_the_backend() -> None:
    assert json.loads(CONTRACT.read_text(encoding="utf-8")) == app.openapi(), (
        "run `make contract` and commit contract/openapi.json and frontend/lib/api/schema.d.ts"
    )


# --- error shapes of docs/api-contract.md, on every kind of bad input ------------------------

PERSONA = dict(
    name="Contract Can",
    openness=30,
    conscientiousness=80,
    extraversion=50,
    agreeableness=60,
    neuroticism=20,
    age=34,
    gender="male",
    country="TR",
    occupation="Nurse",
    usualDevice="phone",
    techFamiliarity="inexperienced",
)
NULL, HALF_PAIR = "a\x00b", "a\ud800b"  # PostgreSQL can store neither


def _post(api, path: str, body: dict):
    # json.dumps escapes the half pair, as a browser does
    return api.post(path, content=json.dumps(body), headers={"content-type": "application/json"})


def test_a_type_error_does_not_hide_the_other_invalid_fields(api) -> None:
    r = _post(
        api, f"/workspaces/{api.my_ws}/personas", dict(PERSONA, name=7, age=200, usualDevice="tv")
    )
    assert r.status_code == 422
    assert r.json() == {"error": "validation", "invalidFields": ["name", "age", "usualDevice"]}
    r = _post(api, f"/workspaces/{api.my_ws}/tests", dict(name=7, targetUrl="x", checkpoints="ab"))
    assert r.status_code == 422
    assert set(r.json()["invalidFields"]) == {
        "name",
        "targetUrl",
        "goal",
        "successCondition",
        "checkpoints",
        "personas",
    }


@pytest.mark.parametrize("value", [True, "30"])
def test_only_a_json_number_is_a_number(api, value) -> None:
    r = _post(api, f"/workspaces/{api.my_ws}/personas", dict(PERSONA, openness=value))
    assert (r.status_code, r.json().get("invalidFields")) == (422, ["openness"])
    r = _post(api, f"/workspaces/{api.my_ws}/personas/generate", dict(count=value))
    assert (r.status_code, r.json().get("code")) == (422, "too_many_to_generate")


@pytest.mark.parametrize("value", [NULL, HALF_PAIR])
def test_text_that_cannot_be_stored_names_the_field(api, value) -> None:
    r = _post(api, f"/workspaces/{api.my_ws}/personas", dict(PERSONA, name=value, occupation=value))
    assert (r.status_code, r.json().get("invalidFields")) == (422, ["name", "occupation"])

    text = value + " long enough for a goal"
    body = dict(name=value, targetUrl="https://a.com/" + value, goal=text, successCondition=text)
    r = _post(api, f"/workspaces/{api.my_ws}/tests", dict(body, checkpoints=[value]))
    assert r.status_code == 422
    assert {"name", "targetUrl", "goal", "successCondition", "checkpoints"} <= set(
        r.json()["invalidFields"]
    )

    test_id = api.create_test()["id"]
    r = api.put(
        f"/tests/{test_id}/credentials",
        content=json.dumps(dict(username=value, password=value)),
        headers={"content-type": "application/json"},
    )
    assert (r.status_code, r.json().get("invalidFields")) == (422, ["username", "password"])


@pytest.mark.parametrize("path", ["/personas/abc", "/tests/abc", "/workspaces/abc/personas"])
def test_an_id_that_is_not_a_uuid_answers_like_an_unknown_one(api, path) -> None:
    r = api.get(path)
    assert (r.status_code, r.json()) == (404, {"error": "not_found"})
