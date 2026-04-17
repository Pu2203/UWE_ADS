from __future__ import annotations

import bcrypt


def hash_password(password: str) -> str:
	if not password:
		raise ValueError("Password cannot be empty")
	password_bytes = password.encode("utf-8")
	hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
	return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
	if not password or not password_hash:
		return False
	return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))

# ── NI number hashing (Author: Aceline - 24019399) ──

import hashlib

def hash_ni_number(ni: str) -> bytes:
    """SHA-256 hash of NI number for duplicate detection lookups."""
    normalised = ni.upper().replace(" ", "")
    return hashlib.sha256(normalised.encode("utf-8")).digest()

def encode_ni_number(ni: str) -> bytes:
    """Encode NI number for storage (ni_cipher column).
    In production this would use AES encryption with a key vault.
    For this coursework we store the normalised bytes.
    """
    normalised = ni.upper().replace(" ", "")
    return normalised.encode("utf-8")