"""Salted password hashing (FR-ACC-02, NFR-SEC-02).

Uses scrypt from the Python standard library: a standard, memory-hard password
hashing function with a random 16-byte salt per password. The stored string
records the parameters so they can be raised later without breaking old hashes:

    scrypt$<n>$<r>$<p>$<salt b64>$<hash b64>
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

N, R, P = 2**14, 8, 1
DKLEN = 32
_PREFIX = "scrypt"

# Password rules are To Be Confirmed in the SRDS (UC-29); these are configurable defaults.
MAX_PASSWORD_LENGTH = 128


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P, dklen=DKLEN)
    return f"{_PREFIX}${N}${R}${P}${_b64(salt)}${_b64(dk)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        prefix, n, r, p, salt_b64, hash_b64 = stored.split("$")
        if prefix != _PREFIX:
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=int(n), r=int(r), p=int(p),
                            dklen=len(expected))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(dk, expected)


# A fixed hash used to spend the same time when a username does not exist,
# so response timing does not reveal which usernames exist.
DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def password_problems(password: str, min_length: int, username: str | None = None) -> list[str]:
    """Return the reasons a new password is not acceptable (empty list = acceptable)."""
    problems: list[str] = []
    if len(password) < min_length:
        problems.append(f"Password must be at least {min_length} characters long.")
    if len(password) > MAX_PASSWORD_LENGTH:
        problems.append(f"Password must be at most {MAX_PASSWORD_LENGTH} characters long.")
    if password.strip() != password:
        problems.append("Password must not start or end with a space.")
    if username and password.lower() == username.lower():
        problems.append("Password must not be the same as the username.")
    return problems
