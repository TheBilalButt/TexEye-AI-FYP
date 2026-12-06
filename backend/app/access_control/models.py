"""Access Control tables: ROLE, ROLE_PERMISSION, USER (SRDS Table 5.7) and the
technical AUTH_SESSION table (infrastructure for UC-07/UC-28; not a domain entity)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.data_access.db import Base, utcnow


class Role(Base):
    __tablename__ = "role"
    role_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    permission_rows: Mapped[list[RolePermission]] = relationship(
        back_populates="role", cascade="all, delete-orphan", lazy="selectin")

    @property
    def permissions(self) -> list[str]:
        return sorted(p.permission for p in self.permission_rows)

    def can_do(self, action: str) -> bool:
        """Role.canDo(action)."""
        return any(p.permission == action for p in self.permission_rows)


class RolePermission(Base):
    """Multi-valued attribute ROLE.permission."""
    __tablename__ = "role_permission"
    role_id: Mapped[int] = mapped_column(ForeignKey("role.role_id"), primary_key=True)
    permission: Mapped[str] = mapped_column(String(60), primary_key=True)
    role: Mapped[Role] = relationship(back_populates="permission_rows")


class User(Base):
    __tablename__ = "user"
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("role.role_id"), nullable=False)

    role: Mapped[Role] = relationship(lazy="joined")


class AuthSession(Base):
    """Technical table: one row per signed-in session. Stores only a SHA-256 digest of the token."""
    __tablename__ = "auth_session"
    __table_args__ = (CheckConstraint("client IN ('web', 'mobile')", name="client"),)

    session_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.user_id"), nullable=False, index=True)
    client: Mapped[str] = mapped_column(String(10), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(lazy="joined")
