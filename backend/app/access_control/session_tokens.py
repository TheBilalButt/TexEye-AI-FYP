"""Session tokens (UC-07, UC-28, NFR-SEC-04).

The client receives a random opaque token. Only its SHA-256 digest is stored in
the technical AUTH_SESSION table, so a database leak does not reveal usable
tokens. Sign Out revokes the row on the server, so the token stops working
immediately, even if a copy of it remains somewhere.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta


def new_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, token_digest(token)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("ascii", "ignore")).hexdigest()


def session_state(*, now: datetime, created_at: datetime, last_seen_at: datetime,
                  revoked_at: datetime | None, idle_minutes: int, absolute_hours: int) -> str:
    """Return 'active', 'revoked', 'idle_expired' or 'expired'."""
    if revoked_at is not None:
        return "revoked"
    if now - last_seen_at > timedelta(minutes=idle_minutes):
        return "idle_expired"
    if now - created_at > timedelta(hours=absolute_hours):
        return "expired"
    return "active"
