"""CredentialCipher (SDD Figure 19): Fernet encryption for test passwords (SRS-NFR-SEC-01).

The key comes from the CREDENTIAL_KEY environment variable, never from the database or the
repository.
"""

import logging

from cryptography.fernet import Fernet

log = logging.getLogger(__name__)


class FernetCredentialCipher:
    def __init__(self, key: str | None) -> None:
        if not key:
            log.warning(
                "CREDENTIAL_KEY is not set: using a temporary key. Saved passwords cannot be "
                "read after a restart. Set CREDENTIAL_KEY on staging."
            )
            key = Fernet.generate_key().decode()
        self._fernet = Fernet(key.encode() if isinstance(key, str) else key)

    def encrypt(self, plain_text: str) -> str:
        return self._fernet.encrypt(plain_text.encode("utf-8")).decode("ascii")

    def decrypt(self, cipher_text: str) -> str:
        return self._fernet.decrypt(cipher_text.encode("ascii")).decode("utf-8")
