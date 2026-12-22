"""SDD-UT-SET-17 Test.setCredentials(), getMaskedPassword(), removeCredentials()

Traces to FR-SET-31, FR-SET-32, FR-SET-34, NFR-SEC-01."""

import pytest
from fakes import StubCipher, make_test

from app.infra.credential_cipher import FernetCredentialCipher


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


def test_staging_needs_a_fixed_key() -> None:
    """A temporary key would make the saved passwords unreadable after a restart."""
    with pytest.raises(RuntimeError, match="CREDENTIAL_KEY"):
        FernetCredentialCipher("", "staging")
    cipher = FernetCredentialCipher("", "local")  # a developer machine may use a temporary key
    assert cipher.decrypt(cipher.encrypt("S3cret!pw")) == "S3cret!pw"
