"""Machine and Hardware services for phase 1.

Machine.checkDevices() needs the camera and encoder integration of semester 8.
Until then the device state is reported honestly as "not_integrated", and the
Start Inspection action is unavailable.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common_types.enums import ACTIVE_INSPECTION_STATUSES
from app.common_types.errors import NotFound
from app.machine_hardware.models import Machine

DEVICE_NOT_INTEGRATED = {
    "state": "not_integrated",
    "label": "Not connected",
    "detail": "Device integration is planned for the next development phase.",
}


def list_machines(db: Session) -> list[Machine]:
    return list(db.execute(select(Machine).order_by(Machine.name)).scalars())


def get_machine(db: Session, machine_id: int, *, for_update: bool = False) -> Machine:
    q = select(Machine).where(Machine.machine_id == machine_id)
    if for_update:
        q = q.with_for_update(of=Machine)  # serialises preparation on one machine (PostgreSQL)
    m = db.execute(q).scalar_one_or_none()
    if m is None:
        raise NotFound("MACHINE_NOT_FOUND", "Inspection machine not found.")
    return m


def active_inspection(db: Session, machine_id: int):
    """Machine.hasActiveInspection(): the machine's Ready or Running inspection, if any."""
    from app.inspection_records.models import Inspection
    return db.execute(select(Inspection).where(
        Inspection.machine_id == machine_id,
        Inspection.status.in_([s.value for s in ACTIVE_INSPECTION_STATUSES]))).scalar_one_or_none()


def machine_out(db: Session, m: Machine) -> dict:
    act = active_inspection(db, m.machine_id)
    return {
        "machine_id": m.machine_id,
        "name": m.name,
        "is_set_up": m.set_up_at is not None,
        "devices": {"camera": DEVICE_NOT_INTEGRATED, "encoder": DEVICE_NOT_INTEGRATED},
        "can_start_inspection": False,
        "active_inspection": None if act is None else {
            "inspection_id": act.inspection_id, "status": act.status,
            "roll_code": act.roll.roll_code, "operator_name": act.operator.name,
        },
    }
