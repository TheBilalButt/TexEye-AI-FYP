from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

from app.access_control.permissions import Client

USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,50}$")


class SignInIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)
    client: Client

    @field_validator("username", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=1, max_length=128)
    confirm_password: str = Field(min_length=1, max_length=128)


class UserCreateIn(BaseModel):
    """UC-05 step 2: name, username, first password and role."""
    name: str = Field(min_length=2, max_length=100)
    username: str
    password: str = Field(min_length=1, max_length=128)
    role_id: int

    @field_validator("name", mode="before")
    @classmethod
    def _strip_name(cls, v):
        return " ".join(v.split()) if isinstance(v, str) else v

    @field_validator("username", mode="before")
    @classmethod
    def _check_username(cls, v):
        v = v.strip() if isinstance(v, str) else v
        if not isinstance(v, str) or not USERNAME_RE.match(v):
            raise ValueError("Username must be 3–50 characters: letters, digits, dot, dash or underscore.")
        return v


class SetRoleIn(BaseModel):
    role_id: int


class RoleOut(BaseModel):
    role_id: int
    name: str
    permissions: list[str]


class UserOut(BaseModel):
    user_id: int
    name: str
    username: str
    is_active: bool
    role_id: int
    role_name: str


class MeOut(UserOut):
    permissions: list[str]
    client: str
