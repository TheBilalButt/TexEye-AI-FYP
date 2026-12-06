"""Roll and Inventory tables: FABRIC_ROLL, ROLL_HISTORY (SRDS Table 5.7).

FABRIC_ROLL.area_id (FK to STORAGE_AREA) is added with the storage features of
semester 8 (UC-13); STORAGE_AREA and SCRAP_REQUEST are not created in this phase.
FABRIC_ROLL.result is derived from the latest inspection's RESULT and is not stored.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.access_control.models import User
from app.data_access.db import Base, utcnow

ROLL_STATUSES = "('Registered','InInspection','Inspected','Stored','Disposed')"
HISTORY_TYPES = "('Registration','StatusChange','ResultChange','ReviewDecision','PlaceChange')"


class FabricRoll(Base):
    __tablename__ = "fabric_roll"
    __table_args__ = (
        CheckConstraint(f"status IN {ROLL_STATUSES}", name="status"),
        CheckConstraint("length_m > 0", name="length_positive"),
        CheckConstraint("width_cm > 0", name="width_positive"),
    )

    roll_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    roll_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    article_no: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    lot_no: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    length_m: Mapped[Decimal] = mapped_column(Numeric(9, 2), nullable=False)
    width_cm: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Registered", index=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    added_by: Mapped[int] = mapped_column(ForeignKey("user.user_id"), nullable=False)

    added_by_user: Mapped[User] = relationship(lazy="joined")
    history: Mapped[list[RollHistory]] = relationship(
        back_populates="roll", order_by="RollHistory.changed_at", lazy="selectin")


class RollHistory(Base):
    """Rows are written once and never edited (NFR-SEC-05)."""
    __tablename__ = "roll_history"
    __table_args__ = (CheckConstraint(f"type IN {HISTORY_TYPES}", name="type"),)

    history_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    old_value: Mapped[str | None] = mapped_column(String(100))
    new_value: Mapped[str | None] = mapped_column(String(100))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    roll_id: Mapped[int] = mapped_column(ForeignKey("fabric_roll.roll_id"), nullable=False, index=True)
    changed_by: Mapped[int | None] = mapped_column(ForeignKey("user.user_id"))

    roll: Mapped[FabricRoll] = relationship(back_populates="history")
    changed_by_user: Mapped[User | None] = relationship(lazy="joined")
