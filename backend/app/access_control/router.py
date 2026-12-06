from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.access_control import service
from app.access_control.deps import CurrentUser, get_current, require
from app.access_control.models import Role, User
from app.access_control.permissions import Client, Perm, client_for_role
from app.access_control.schemas import ChangePasswordIn, SetRoleIn, SignInIn, UserCreateIn
from app.common_types.api import ok
from app.config import get_settings
from app.data_access.db import get_db

auth = APIRouter(prefix="/api/auth", tags=["Access Control"])
users = APIRouter(prefix="/api/users", tags=["Access Control"])


def user_out(u: User) -> dict:
    return {"user_id": u.user_id, "name": u.name, "username": u.username, "is_active": u.is_active,
            "role_id": u.role_id, "role_name": u.role.name}


def role_out(r: Role) -> dict:
    return {"role_id": r.role_id, "name": r.name, "permissions": r.permissions}


def me_out(u: User) -> dict:
    return {**user_out(u), "permissions": u.role.permissions, "client": client_for_role(u.role.name).value}


@auth.post("/sign-in", summary="UC-07 Sign In")
def sign_in(body: SignInIn, response: Response, db: Session = Depends(get_db)):
    user, token = service.sign_in(db, body.username, body.password, body.client)
    s = get_settings()
    data = {"user": me_out(user)}
    if body.client == Client.web:
        response.set_cookie(s.session_cookie_name, token, httponly=True, secure=s.cookie_secure,
                            samesite="strict", path="/api", max_age=s.session_absolute_hours * 3600)
    else:
        data["token"] = token           # the mobile app keeps it in encrypted SecureStore
    return ok(data)


@auth.post("/sign-out", summary="UC-28 Sign Out")
def sign_out(response: Response, current: CurrentUser = Depends(get_current), db: Session = Depends(get_db)):
    service.sign_out(db, current.session)
    response.delete_cookie(get_settings().session_cookie_name, path="/api")
    return ok({"signed_out": True})


@auth.get("/me", summary="The signed-in user, role and permissions")
def me(current: CurrentUser = Depends(get_current)):
    return ok(me_out(current.user))


@auth.post("/change-password", summary="UC-29 Change Password")
def change_password(body: ChangePasswordIn, current: CurrentUser = Depends(require(Perm.ACCOUNT_SELF)),
                    db: Session = Depends(get_db)):
    service.change_password(db, current.user, current.session, body.current_password, body.new_password,
                            body.confirm_password)
    return ok({"changed": True})


# ------------------------------------------------------------------------------ UC-05
@users.get("/roles", summary="The five roles and their permissions")
def roles(_: CurrentUser = Depends(require(Perm.USER_MANAGE)), db: Session = Depends(get_db)):
    return ok([role_out(r) for r in service.list_roles(db)])


@users.get("/stats", summary="Administrator dashboard figures (from stored records)")
def stats(_: CurrentUser = Depends(require(Perm.USER_MANAGE)), db: Session = Depends(get_db)):
    return ok(service.user_stats(db))


@users.get("", summary="List users with role and active state (UC-05 step 1)")
def list_users(search: str | None = Query(None, max_length=60), role_id: int | None = None,
               active: bool | None = None,
               _: CurrentUser = Depends(require(Perm.USER_MANAGE)), db: Session = Depends(get_db)):
    return ok([user_out(u) for u in service.list_users(db, search=search, role_id=role_id, active=active)])


@users.get("/{user_id}", summary="User account details")
def get_user(user_id: int, _: CurrentUser = Depends(require(Perm.USER_MANAGE)), db: Session = Depends(get_db)):
    return ok(user_out(service.get_user(db, user_id)))


@users.post("", status_code=201, summary="Add user (UC-05 steps 2–3)")
def create_user(body: UserCreateIn, _: CurrentUser = Depends(require(Perm.USER_MANAGE)),
                db: Session = Depends(get_db)):
    u = service.create_user(db, name=body.name, username=body.username, password=body.password,
                            role_id=body.role_id)
    return ok(user_out(u))


@users.put("/{user_id}/role", summary="Change role (UC-05 alternative flow 2a)")
def set_role(user_id: int, body: SetRoleIn, current: CurrentUser = Depends(require(Perm.USER_MANAGE)),
             db: Session = Depends(get_db)):
    return ok(user_out(service.set_role(db, current.user, user_id, body.role_id)))


@users.post("/{user_id}/deactivate", summary="Deactivate (UC-05 alternative flow 2b)")
def deactivate(user_id: int, current: CurrentUser = Depends(require(Perm.USER_MANAGE)),
               db: Session = Depends(get_db)):
    return ok(user_out(service.deactivate(db, current.user, user_id)))
