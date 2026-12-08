"""Machine and Hardware: MACHINE (SRDS Table 5.7).

CAMERA, ROTARY_ENCODER and CALIBRATION_RECORD are created with the hardware
integration of semester 8 (UC-06, UC-15, UC-16). Until then every device is
reported as "not integrated", never as connected.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.data_access.db import Base


class Machine(Base):
    __tablename__ = "machine"
    machine_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    set_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    set_up_by: Mapped[int | None] = mapped_column(ForeignKey("user.user_id"))
