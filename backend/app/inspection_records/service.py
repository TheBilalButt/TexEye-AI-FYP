"""Inspection Records services: UC-01 Scan Roll QR Code (check + prepare) and the
cancellation of a prepared inspection (UC-02 alternative flow 1b)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access_control.models import User
from app.common_types.enums import ACTIVE_INSPECTION_STATUSES, InspectionStatus, label
from app.common_types.errors import Conflict, DomainError, Forbidden, NotFound, ValidationFailed
from app.data_access.db import utcnow
from app.inspection_records.domain import ActiveInspectionRef, prepare_blockers, can_cancel
from app.inspection_records.models import Inspection
from app.machine_hardware import service as machines
from app.roll_inventory import service as rolls
from app.roll_inventory.domain import normalise_scanned_code
from app.roll_inventory.models import FabricRoll


def _ref(i: Inspection | None) -> ActiveInspectionRef | None:
    if i is None:
        return None
    return ActiveInspectionRef(i.inspection_id, i.roll.roll_code, i.machine.name, i.status)


def _roll_active(db: Session, roll_id: int) -> Inspection | None:
    return db.execute(select(Inspection).where(
        Inspection.roll_id == roll_id,
        Inspection.status.in_([s.value for s in ACTIVE_INSPECTION_STATUSES]))).scalar_one_or_none()


def inspection_out(i: Inspection) -> dict:
    return {
        "inspection_id": i.inspection_id, "status": i.status, "status_label": label(i.status),
        "scanned_at": i.scanned_at.isoformat(),
        "roll_code": i.roll.roll_code, "roll_status": i.roll.status, "roll_status_label": label(i.roll.status),
        "machine_id": i.machine_id, "machine_name": i.machine.name,
        "operator_id": i.operator_id, "operator_name": i.operator.name,
        "can_cancel": can_cancel(i.status), "can_start": False,
        "start_unavailable_reason": "Starting an inspection needs the camera and encoder integration "
                                    "planned for the next development phase.",
    }


def _resolve_roll(db: Session, raw_code: str) -> FabricRoll:
    code = normalise_scanned_code(raw_code)
    if code is None:                                                  # 1a: label cannot be read
        raise ValidationFailed("INVALID_ROLL_CODE", "This is not a TexEye AI roll label. Scan again or type the roll code.",
                               [{"field": "roll_code", "message": "Expected a code like TX-20261206-0001."}])
    roll = rolls.find_roll(db, code)                                  # Database.findRoll(rollCode)
    if roll is None:                                                  # 2a: roll not registered
        raise NotFound("ROLL_NOT_FOUND", f"Roll {code} is not registered.")
    return roll


def check_roll(db: Session, raw_code: str, machine_id: int, operator: User) -> dict:
    """UC-01 steps 1–4: find the roll, check canInspect() and hasActiveInspection(), and return
    the roll details with every reason that blocks preparation. Nothing is saved."""
    roll = _resolve_roll(db, raw_code)
    machine = machines.get_machine(db, machine_id)
    latest = rolls.latest_result(db, roll.roll_id)
    m_act = machines.active_inspection(db, machine.machine_id)
    r_act = _roll_active(db, roll.roll_id)

    # Repeated scan of a roll this operator already prepared on this machine: show it, do not fail.
    already = (m_act is not None and m_act.roll_id == roll.roll_id and m_act.status == InspectionStatus.Ready.value)
    blockers = [] if already else prepare_blockers(roll_status=roll.status, latest_result=latest,
                                                   machine_active=_ref(m_act), roll_active=_ref(r_act))
    return {
        "roll": rolls.roll_out(db, roll),
        "machine": {"machine_id": machine.machine_id, "name": machine.name},
        "can_prepare": not blockers and not already,
        "already_prepared": inspection_out(m_act) if already else None,
        "blockers": [{"code": b.code, "message": b.message} for b in blockers],
    }


def prepare(db: Session, raw_code: str, machine_id: int, operator: User) -> Inspection:
    """Inspection.prepare(roll, machine, operator), UC-01 steps 5–7.

    All checks are repeated inside the transaction with the machine row locked, and the
    partial unique indexes reject a second active inspection even if two requests race.
    The roll's lifecycle status is not changed. Earlier inspections are kept.
    """
    roll = _resolve_roll(db, raw_code)
    machine = machines.get_machine(db, machine_id, for_update=True)
    latest = rolls.latest_result(db, roll.roll_id)
    m_act = machines.active_inspection(db, machine.machine_id)
    r_act = _roll_active(db, roll.roll_id)
    blockers = prepare_blockers(roll_status=roll.status, latest_result=latest,
                                machine_active=_ref(m_act), roll_active=_ref(r_act))
    if blockers:
        db.rollback()
        raise Conflict(blockers[0].code, blockers[0].message,
                       [{"code": b.code, "message": b.message} for b in blockers])
    insp = Inspection(scanned_at=utcnow(), status=InspectionStatus.Ready.value, is_counted=False,
                      roll_id=roll.roll_id, machine_id=machine.machine_id, operator_id=operator.user_id)
    db.add(insp)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("MACHINE_BUSY", "Another inspection was prepared on this machine or for this roll "
                                       "at the same moment. Scan again to see its details.")
    db.refresh(insp)
    return insp


def get_inspection(db: Session, inspection_id: int) -> Inspection:
    i = db.get(Inspection, inspection_id)
    if i is None:
        raise NotFound("INSPECTION_NOT_FOUND", "Inspection not found.")
    return i


def cancel(db: Session, inspection_id: int, operator: User) -> Inspection:
    """Inspection.cancel(): Ready -> Cancelled. The record is kept, the roll keeps its status
    and the machine is free again (it no longer has a Ready or Running inspection)."""
    insp = db.execute(select(Inspection).where(Inspection.inspection_id == inspection_id)
                      # lock only the inspection row: PostgreSQL rejects FOR UPDATE on the
                      # nullable side of the eager-loaded outer joins (roll, machine, operator)
                      .with_for_update(of=Inspection)).scalar_one_or_none()
    if insp is None:
        raise NotFound("INSPECTION_NOT_FOUND", "Inspection not found.")
    if insp.operator_id != operator.user_id:
        raise Forbidden("NOT_YOUR_INSPECTION", "Only the operator who prepared this inspection can cancel it.")
    if not can_cancel(insp.status):
        raise DomainError("CANNOT_CANCEL", f"Only a Ready inspection can be cancelled; this one is "
                                           f"{label(insp.status)}.", status_code=409)
    insp.status = InspectionStatus.Cancelled.value
    db.commit()
    db.refresh(insp)
    return insp


def current_for_operator(db: Session, operator: User, machine_id: int | None) -> Inspection | None:
    q = select(Inspection).where(Inspection.status.in_([s.value for s in ACTIVE_INSPECTION_STATUSES]))
    q = q.where(Inspection.machine_id == machine_id) if machine_id else q.where(Inspection.operator_id == operator.user_id)
    return db.execute(q.order_by(Inspection.scanned_at.desc())).scalars().first()
