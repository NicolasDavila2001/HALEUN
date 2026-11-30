"""Symmetric encryption helpers for user-supplied AI provider API keys (BYOK)."""

import base64
import hashlib

from django.conf import settings


def _get_fernet():
    """Return a Fernet instance keyed from settings, raising clearly if cryptography is missing."""
    try:
        from cryptography.fernet import Fernet
    except ImportError as exc:
        raise RuntimeError(
            "The 'cryptography' package is required to encrypt or decrypt API keys."
        ) from exc

    configured_key = getattr(settings, 'API_KEY_ENCRYPTION_KEY', '').strip()
    if configured_key:
        key_bytes = configured_key.encode('utf-8')
    else:
        digest = hashlib.sha256(settings.SECRET_KEY.encode('utf-8')).digest()
        key_bytes = base64.urlsafe_b64encode(digest)
    return Fernet(key_bytes)


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a plaintext API key for storage in AIConnection."""
    if not plaintext:
        return ''
    token = _get_fernet().encrypt(plaintext.encode('utf-8'))
    return token.decode('utf-8')


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a stored API key from AIConnection."""
    if not ciphertext:
        return ''
    plain = _get_fernet().decrypt(ciphertext.encode('utf-8'))
    return plain.decode('utf-8')
