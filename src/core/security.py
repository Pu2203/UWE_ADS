from __future__ import annotations

import hashlib
import hmac
import secrets
import string
from base64 import urlsafe_b64decode
from base64 import urlsafe_b64encode

try:
    import bcrypt  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover - depends on local environment
    bcrypt = None

_PBKDF2_PREFIX = "pbkdf2_sha256"
_PBKDF2_ITERATIONS = 390000


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("Password cannot be empty")
    password_bytes = password.encode("utf-8")
    if bcrypt is not None:
        hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
        return hashed.decode("utf-8")

    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password_bytes,
        salt,
        _PBKDF2_ITERATIONS,
    )
    salt_text = urlsafe_b64encode(salt).decode("ascii")
    digest_text = urlsafe_b64encode(digest).decode("ascii")
    return f"{_PBKDF2_PREFIX}${_PBKDF2_ITERATIONS}${salt_text}${digest_text}"


def verify_password(password: str, password_hash: str) -> bool:
    if not password or not password_hash:
        return False
    if password_hash.startswith(f"{_PBKDF2_PREFIX}$"):
        try:
            _, iteration_text, salt_text, digest_text = password_hash.split("$", 3)
            iterations = int(iteration_text)
            salt = urlsafe_b64decode(salt_text.encode("ascii"))
            expected = urlsafe_b64decode(digest_text.encode("ascii"))
        except Exception:
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(actual, expected)

    if bcrypt is None:
        return False
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def generate_token_hash() -> str:
    raw_token = secrets.token_urlsafe(32)
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_temporary_password(length: int = 12) -> str:
    if length < 8:
        raise ValueError("Temporary password length must be at least 8 characters.")
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


# NI number hashing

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

# Author: Sadhman - 24060963 (RBAC implementation)
from functools import wraps
from src.core.exceptions import OperationNotAllowedError
from src.core.session_state import session_state

def require_role(allowed_roles: list[str]):
    """
    RBAC Decorator: Ensures the logged-in user has one of the allowed roles.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            current_user = session_state.get_current_user()
            if not current_user:
                raise OperationNotAllowedError("You must be logged in.")
            
            if current_user.role not in allowed_roles:
                raise OperationNotAllowedError(f"Access Denied. Requires one of: {allowed_roles}")
            
            return func(*args, **kwargs)
        return wrapper
    return decorator