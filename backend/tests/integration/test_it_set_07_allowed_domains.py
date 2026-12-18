"""SDD-IT-SET-07 Allowed domain endpoint -> PostgreSQL"""

from it_support import count


def test_add_refuse_remove(api, db) -> None:
    tid = api.create_test()["id"]
    r = api.post(f"/tests/{tid}/allowed-domains", json={"host": "auth.example.com"})
    assert r.status_code == 201 and r.json()["targetDomain"] == "myapp.com"
    assert count(db, "SELECT count(*) FROM test_allowed_domain WHERE test_id = :t", t=tid) == 1

    r = api.post(f"/tests/{tid}/allowed-domains", json={"host": "https://auth.example.com/login"})
    assert r.status_code == 422 and r.json()["code"] == "host_has_scheme_port_or_path"

    assert api.delete(f"/tests/{tid}/allowed-domains/auth.example.com").status_code == 200
    assert count(db, "SELECT count(*) FROM test_allowed_domain WHERE test_id = :t", t=tid) == 0
