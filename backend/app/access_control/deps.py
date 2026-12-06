"""Request authentication and backend role checks (FR-ACC-04, NFR-SEC-01).

Web clients send the session token in an HttpOnly cookie; the mobile app sends it
as "Authorization: Bearer <token>". Every protected endpoint declares the
permission it needs with require(...). Hiding a menu item is never the only check.
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.access_control.models import AuthSession, User
from app.access_control.session_tokens import session_state, token_digest
from app.common_types.errors import Forbidden, Unauthenticated
from app.config import get_settings
from app.data_access.db import get_db, utcnow


@dataclass
class CurrentUser:
    user: User
    session: AuthSession

    @property
    def permissions(self) -> list[str]:
        return self.user.role.permissions


def _extract_token(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip() or None
    return request.cookies.get(get_settings().session_cookie_name)


def get_current(request: Request, db: Session = Depends(get_db)) -> CurrentUser:
    token = _extract_token(request)
    if not token:
        raise Unauthenticated("NOT_SIGNED_IN", "Please sign in.")
    s = get_settings()
    sess = db.query(AuthSession).filter(AuthSession.token_hash == token_digest(token)).one_or_none()
    if sess is None:
        raise Unauthenticated("NOT_SIGNED_IN", "Please sign in.")
    now = utcnow()
    state = session_state(now=now, created_at=_aware(sess.created_at), last_seen_at=_aware(sess.last_seen_at),
                          revoked_at=sess.revoked_at, idle_minutes=s.session_idle_minutes,
                          absolute_hours=s.session_absolute_hours)
    if state != "active":
        if sess.revoked_at is None:
            sess.revoked_at = now
            db.commit()
        raise Unauthenticated("SESSION_EXPIRED", "Your session has ended. Please sign in again.")
    if not sess.user.is_active:
        sess.revoked_at = now
        db.commit()
        raise Unauthenticated("NOT_SIGNED_IN", "Please sign in.")
    sess.last_seen_at = now
    db.commit()
    return CurrentUser(user=sess.user, session=sess)


def require(permission: str):
    """Dependency factory: the signed-in user's role must grant `permission` (Role.canDo)."""
    def checker(current: CurrentUser = Depends(get_current)) -> CurrentUser:
        if not current.user.role.can_do(permission):
            raise Forbidden("ACCESS_DENIED", "Your role does not allow this action.")
        return current
    return checker


def _aware(dt):
    # SQLite returns naive datetimes; treat them as UTC.
    from datetime import timezone
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
