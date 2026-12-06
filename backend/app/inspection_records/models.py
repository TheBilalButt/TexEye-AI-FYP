"""Inspection Records: INSPECTION (SRDS Table 5.7).

Two partial unique indexes make duplicate active inspections impossible even when
two phones send requests at the same moment:
  * one Ready/Running inspection per machine (Machine.hasActiveInspection)
  * one Ready/Running inspection per roll
DEFECT, ALERT and UNCHECKED_AREA come with live inspection in semester 8.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.access_control.models import User
from app.data_access.db import Base, utcnow
from app.machine_hardware.models import Machine
from app.roll_inventory.models import FabricRoll

ACTIVE = "status IN ('Ready', 'Running')"


class Inspection(Base):
    __tablename__ = "inspection"
    __table_args__ = (
        CheckConstraint("status IN ('Ready','Running','Ended','Cancelled')", name="status"),
        CheckConstraint("stop_reason IS NULL OR stop_reason IN ('Finished','StoppedEarly')", name="stop_reason"),
        Index("uq_inspection_active_machine", "machine_id", unique=True,
              postgresql_where=text(ACTIVE), sqlite_where=text(ACTIVE)),
        Index("uq_inspection_active_roll", "roll_id", unique=True,
              postgresql_where=text(ACTIVE), sqlite_where=text(ACTIVE)),
    )

    inspection_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scanned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    stop_reason: Mapped[str | None] = mapped_column(String(20))
    measured_length_m: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Ready")
    is_counted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    roll_id: Mapped[int] = mapped_column(ForeignKey("fabric_roll.roll_id"), nullable=False, index=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.machine_id"), nullable=False, index=True)
    operator_id: Mapped[int] = mapped_column(ForeignKey("user.user_id"), nullable=False)

    roll: Mapped[FabricRoll] = relationship(lazy="joined")
    machine: Mapped[Machine] = relationship(lazy="joined")
    operator: Mapped[User] = relationship(lazy="joined")
