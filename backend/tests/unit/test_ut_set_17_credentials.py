"""SDD-UT-SET-17 Test.setCredentials(), getMaskedPassword(), removeCredentials()

Traces to FR-SET-31, FR-SET-32, FR-SET-34, NFR-SEC-01."""

from fakes import StubCipher, make_test


def test_credentials_lifecycle() -> None:
    t, cipher = make_test(), StubCipher()
    t.set_credentials("tester", "S3cret!pw", cipher)
    creds = t.credentials
    assert creds.username == "tester"
    assert creds.encrypted_password == "enc(S3cret!pw)"
    assert "S3cret!pw" not in vars(creds).values()
    masked = creds.get_masked_password()
    assert set(masked) == {"•"} and "S3cret!pw" not in masked

    t.set_credentials("tester2", "N3w!pw", cipher)
    assert t.credentials.username == "tester2"
    t.remove_credentials()
    assert t.credentials is None
