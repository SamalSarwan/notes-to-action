"""Fernet-based encryption for Google OAuth tokens at rest.

Tokens are encrypted before being written to the ``google_credentials``
table and decrypted only in memory when needed to call Google's APIs — see
:func:`app.services.google_tasks_client.get_valid_credentials`.
"""

from cryptography.fernet import Fernet

from app.core.config import get_settings

_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    """Returns the process-wide cipher, building it once from ``TOKEN_ENCRYPTION_KEY``.

    :return: The cached Fernet cipher instance.
    :rtype: cryptography.fernet.Fernet
    """
    global _fernet
    if _fernet is None:
        _fernet = Fernet(get_settings().token_encryption_key.encode())
    return _fernet


def encrypt(value: str) -> str:
    """Encrypts a plaintext string for storage.

    :param value: The plaintext value to encrypt (e.g. an access or refresh token).
    :type value: str
    :return: The Fernet-encrypted ciphertext.
    :rtype: str
    """
    return _get_fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    """Decrypts a value previously produced by :func:`encrypt`.

    :param value: The Fernet-encrypted ciphertext.
    :type value: str
    :return: The original plaintext value.
    :rtype: str
    :raises cryptography.fernet.InvalidToken: If ``value`` wasn't produced
        by the currently configured key (e.g. after rotating
        ``TOKEN_ENCRYPTION_KEY``) or has been tampered with.
    """
    return _get_fernet().decrypt(value.encode()).decode()
