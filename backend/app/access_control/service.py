"""Access Control services: UC-07 Sign In, UC-28 Sign Out, UC-29 Change Password and
UC-05 Manage Users and Roles. Operation names follow the User and Role classes."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access_control.models import AuthSession, Role, User
from app.access_control.passwords import DUMMY_HASH, hash_password, password_problems, verify_password
from app.access_control.permissions import Client, RoleName, client_for_role
from app.access_control.session_tokens import new_token
from app.common_types.errors import Conflict, DomainError, Forbidden, NotFound, ValidationFailed
from app.config import get_settings
from app.data_access.db import utcnow

INVALID_CREDENTIALS = "The username or password is incorrect, or the account is not active."


# ------------------------------------------------------------------ Database.findUser
def find_user(db: Session, username: str) -> User | None:
    return db.execute(select(User).where(func.lower(User.username) == username.lower())).scalar_one_or_none()


# ------------------------------------------------------------------ UC-07 Sign In
def sign_in(db: Session, username: str, password: str, client: Client) -> tuple[User, str]:
    """Returns (user, token). One generic message for every credential failure (FR-ACC-03)."""
    user = find_user(db, username)
    if user is None or not user.is_active:
        # UC-07 2a: refused before the password is checked. Spend the same time hashing
        # so timing does not reveal whether the username exists.
        verify_password(password, DUMMY_HASH)
        raise DomainError("INVALID_CREDENTIALS", INVALID_CREDENTIALS, status_code=401)
    if not verify_password(password, user.password_hash):          # User.signIn(password)
        raise DomainError("INVALID_CREDENTIALS", INVALID_CREDENTIALS, status_code=401)

    expected = client_for_role(user.role.name)
    if expected != client:
        if expected == Client.mobile:
            raise Forbidden("WRONG_APP", "Floor Operators sign in with the TexEye AI mobile app.")
        raise Forbidden("WRONG_APP", "This account uses the TexEye AI web application.")

    token, digest = new_token()
    now = utcnow()
    db.add(AuthSession(token_hash=digest, user_id=user.user_id, client=client.value,
                       created_at=now, last_seen_at=now))
    db.commit()
    return user, token


# ------------------------------------------------------------------ UC-28 Sign Out
def sign_out(db: Session, session: AuthSession) -> None:
    """User.signOut(): the session is revoked on the server, so the token no longer works."""
    if session.revoked_at is None:
        session.revoked_at = utcnow()
    db.commit()


def revoke_all_sessions(db: Session, user_id: int, except_session_id: int | None = None) -> None:
    q = db.query(AuthSession).filter(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
    if except_session_id is not None:
        q = q.filter(AuthSession.session_id != except_session_id)
    q.update({AuthSession.revoked_at: utcnow()}, synchronize_session=False)


# ------------------------------------------------------------------ UC-29 Change Password
def change_password(db: Session, user: User, session: AuthSession, current: str, new: str, confirm: str) -> None:
    issues = []
    if not verify_password(current, user.password_hash):            # step 2: User.signIn(current)
        issues.append({"field": "current_password", "message": "The current password is incorrect."})
    if new != confirm:
        issues.append({"field": "confirm_password", "message": "The new passwords do not match."})
    for p in password_problems(new, get_settings().password_min_length, user.username):
        issues.append({"field": "new_password", "message": p})
    if not issues and verify_password(new, user.password_hash):
        issues.append({"field": "new_password", "message": "The new password must be different from the current one."})
    if issues:
        raise ValidationFailed("PASSWORD_NOT_CHANGED", "The password was not changed.", issues)
    user.password_hash = hash_password(new)                          # User.changePassword(newPassword)
    revoke_all_sessions(db, user.user_id, except_session_id=session.session_id)  # sign out other devices
    db.commit()


# ------------------------------------------------------------------ UC-05 Manage Users and Roles
def list_roles(db: Session) -> list[Role]:
    return list(db.execute(select(Role).order_by(Role.role_id)).scalars())


def get_role(db: Session, role_id: int) -> Role:
    role = db.get(Role, role_id)
    if role is None:
        raise ValidationFailed("UNKNOWN_ROLE", "Choose one of the five roles.",
                               [{"field": "role_id", "message": "Unknown role."}])
    return role


def list_users(db: Session, *, search: str | None = None, role_id: int | None = None,
               active: bool | None = None) -> list[User]:
    q = select(User).join(Role)
    if search:
        like = f"%{search.strip().lower()}%"
        q = q.where(func.lower(User.name).like(like) | func.lower(User.username).like(like))
    if role_id is not None:
        q = q.where(User.role_id == role_id)
    if active is not None:
        q = q.where(User.is_active == active)
    return list(db.execute(q.order_by(User.name)).scalars())


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFound("USER_NOT_FOUND", "User not found.")
    return user


def create_user(db: Session, *, name: str, username: str, password: str, role_id: int) -> User:
    """User.create(name, username, password, role) — static operation."""
    role = get_role(db, role_id)
    problems = password_problems(password, get_settings().password_min_length, username)
    if problems:
        raise ValidationFailed("INVALID_PASSWORD", "The first password is not acceptable.",
                               [{"field": "password", "message": p} for p in problems])
    if find_user(db, username) is not None:                         # 3a: username already used
        raise Conflict("USERNAME_TAKEN", "This username is already used. Nothing was saved.",
                       [{"field": "username", "message": "Username already used."}])
    user = User(name=name, username=username, password_hash=hash_password(password),
                is_active=True, role_id=role.role_id)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:                                          # two admins at the same moment
        db.rollback()
        raise Conflict("USERNAME_TAKEN", "This username is already used. Nothing was saved.",
                       [{"field": "username", "message": "Username already used."}])
    db.refresh(user)
    return user


def set_role(db: Session, admin: User, user_id: int, role_id: int) -> User:
    """User.setRole(role) — alternative flow 2a."""
    user = get_user(db, user_id)
    role = get_role(db, role_id)
    if user.user_id == admin.user_id and role.name != RoleName.Administrator.value:
        raise Forbidden("OWN_ROLE", "You cannot remove the Administrator role from your own account.")
    if user.role_id != role.role_id:
        user.role_id = role.role_id
        revoke_all_sessions(db, user.user_id)   # the user signs in again and gets the new role's home screen
        db.commit()
        db.refresh(user)
    return user


def deactivate(db: Session, admin: User, user_id: int) -> User:
    """User.deactivate() — alternative flow 2b. Users are never deleted (UC-05 special requirement)."""
    user = get_user(db, user_id)
    if user.user_id == admin.user_id:                               # exception 2c
        raise Forbidden("OWN_ACCOUNT", "You cannot deactivate your own account.")
    if user.is_active:
        user.is_active = False
        revoke_all_sessions(db, user.user_id)
        db.commit()
        db.refresh(user)
    return user


def user_stats(db: Session) -> dict:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    active = db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(True))) or 0
    rows = db.execute(
        select(Role.role_id, Role.name, func.count(User.user_id))
        .outerjoin(User, (User.role_id == Role.role_id) & User.is_active.is_(True))
        .group_by(Role.role_id, Role.name).order_by(Role.role_id)).all()
    return {"total": total, "active": active, "deactivated": total - active,
            "active_by_role": [{"role_id": r, "role_name": n, "count": c} for r, n, c in rows]}
