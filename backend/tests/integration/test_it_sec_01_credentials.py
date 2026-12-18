"""SDD-IT-SEC-01 Credentials endpoint -> CredentialCipher -> PostgreSQL - NFR-SEC-01"""

from sqlalchemy import text

from app.api.deps import get_cipher


def test_password_stored_encrypted_and_never_returned(api, db) -> None:
    tid = api.create_test()["id"]
    r = api.put(f"/tests/{tid}/credentials", json={"username": "tester", "password": "S3cret!pw"})
    assert r.status_code == 200
    db.rollback()
    stored = bytes(
        db.execute(
            text("SELECT encrypted_password FROM test_credentials WHERE test_id = :t"), {"t": tid}
        ).scalar_one()
    )
    assert b"S3cret!pw" not in stored
    assert get_cipher().decrypt(stored.decode()) == "S3cret!pw"

    body = api.get(f"/tests/{tid}").text
    assert "S3cret!pw" not in body and 'password"' not in body.lower().replace("maskedpassword", "")
    assert api.get(f"/tests/{tid}").json()["credentials"]["username"] == "tester"
