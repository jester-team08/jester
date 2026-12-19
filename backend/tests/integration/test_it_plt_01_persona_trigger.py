"""SDD-IT-PLT-01 Test endpoint and test_persona trigger - FR-PLT-28, FR-SET-17"""

import pytest
from it_support import count
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def test_eleventh_persona_refused_by_endpoint_and_trigger(api, db) -> None:
    ids = [p["id"] for p in api.personas().values()]
    assert len(ids) >= 11
    test = api.create_test(personaIds=ids[:10])
    r = api.put(f"/tests/{test['id']}/personas", json={"personaIds": ids[:11]})
    assert r.status_code == 422 and r.json()["code"] == "persona_limit"

    db.rollback()
    with pytest.raises(IntegrityError, match="at most 10 personas"):
        db.execute(
            text("INSERT INTO test_persona VALUES (:t, :p)"), {"t": test["id"], "p": ids[10]}
        )
    db.rollback()
    assert count(db, "SELECT count(*) FROM test_persona WHERE test_id = :t", t=test["id"]) == 10
