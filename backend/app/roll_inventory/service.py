"""Roll and Inventory services: UC-12 Register Fabric Roll, inventory views and the QR label."""
from __future__ import annotations

import io
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access_control.models import User
from app.common_types.enums import HistoryType, RollStatus, label
from app.common_types.errors import Conflict, NotFound
from app.data_access.db import utcnow
from app.roll_inventory.domain import make_roll_code, next_sequence, roll_code_prefix
from app.roll_inventory.models import FabricRoll, RollHistory
from app.roll_inventory.schemas import RollRegisterIn

MAX_CODE_ATTEMPTS = 5


# ------------------------------------------------------------------ derived result
def latest_result(db: Session, roll_id: int) -> str | None:
    """FabricRoll./result: status of the RESULT of the roll's latest graded inspection.
    Ready or Cancelled inspections have no RESULT and do not hide an earlier one."""
    from app.inspection_records.models import Inspection
    from app.quality_grading.models import Result
    return db.execute(
        select(Result.status).join(Inspection, Inspection.inspection_id == Result.inspection_id)
        .where(Inspection.roll_id == roll_id)
        .order_by(Inspection.scanned_at.desc(), Inspection.inspection_id.desc()).limit(1)
    ).scalar_one_or_none()


def roll_out(db: Session, r: FabricRoll) -> dict:
    res = latest_result(db, r.roll_id)
    return {
        "roll_id": r.roll_id, "roll_code": r.roll_code, "article_no": r.article_no, "lot_no": r.lot_no,
        "length_m": str(r.length_m), "width_cm": str(r.width_cm),
        "status": r.status, "status_label": label(r.status),
        "result": res, "result_label": label(res) if res else None,
        "added_at": r.added_at.isoformat(), "added_by_name": r.added_by_user.name if r.added_by_user else None,
    }


def roll_detail_out(db: Session, r: FabricRoll) -> dict:
    return {**roll_out(db, r), "history": [{
        "history_id": h.history_id, "type": h.type, "type_label": label(h.type),
        "old_value": h.old_value, "new_value": h.new_value,
        "old_value_label": label(h.old_value) if h.old_value else None,
        "new_value_label": label(h.new_value) if h.new_value else None,
        "changed_at": h.changed_at.isoformat(),
        "changed_by_name": h.changed_by_user.name if h.changed_by_user else None,
    } for h in r.history]}


# ------------------------------------------------------------------ Database.findRoll
def find_roll(db: Session, roll_code: str) -> FabricRoll | None:
    return db.execute(select(FabricRoll).where(FabricRoll.roll_code == roll_code)).scalar_one_or_none()


def get_roll(db: Session, roll_code: str) -> FabricRoll:
    r = find_roll(db, roll_code)
    if r is None:
        raise NotFound("ROLL_NOT_FOUND", "No registered roll has this code.")
    return r


# ------------------------------------------------------------------ UC-12
def register_roll(db: Session, data: RollRegisterIn, by: User) -> FabricRoll:
    """Creates the FabricRoll (status Registered, unique roll code) and its Registration
    history entry in ONE transaction: either both are saved or neither is."""
    # The date in the roll code is the mill's calendar day (the server's local time zone),
    # not the UTC day: a roll registered at 01:00 local time must not carry yesterday's date.
    today = datetime.now().astimezone().date()
    for _ in range(MAX_CODE_ATTEMPTS):
        codes = list(db.execute(select(FabricRoll.roll_code)
                                .where(FabricRoll.roll_code.like(roll_code_prefix(today) + "%"))).scalars())
        code = make_roll_code(today, next_sequence(codes))
        now = utcnow()
        roll = FabricRoll(roll_code=code, article_no=data.article_no, lot_no=data.lot_no,
                          length_m=data.length_m, width_cm=data.width_cm,
                          status=RollStatus.Registered.value, added_at=now, added_by=by.user_id)
        db.add(roll)
        try:
            db.flush()                               # gets roll_id; unique roll_code checked here
            db.add(RollHistory(type=HistoryType.Registration.value, old_value=None,
                               new_value=RollStatus.Registered.value, changed_at=now,
                               roll_id=roll.roll_id, changed_by=by.user_id))
            db.commit()
            db.expire(roll)                          # reload so the new history row is included
            return roll
        except IntegrityError:                       # another registration took this code a moment ago
            db.rollback()
    raise Conflict("ROLL_CODE_TAKEN", "Could not generate a free roll code. Please try again.")


def list_rolls(db: Session, *, search: str | None, status: str | None, limit: int, offset: int):
    q = select(FabricRoll)
    if search:
        like = f"%{search.strip().lower()}%"
        q = q.where(func.lower(FabricRoll.roll_code).like(like) | func.lower(FabricRoll.article_no).like(like)
                    | func.lower(FabricRoll.lot_no).like(like))
    if status:
        q = q.where(FabricRoll.status == status)
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = list(db.execute(q.order_by(FabricRoll.added_at.desc(), FabricRoll.roll_id.desc())
                           .limit(limit).offset(offset)).scalars())
    return total, rows


def roll_stats(db: Session) -> dict:
    rows = dict(db.execute(select(FabricRoll.status, func.count()).group_by(FabricRoll.status)).all())
    by_status = [{"status": s.value, "status_label": label(s.value), "count": rows.get(s.value, 0)}
                 for s in RollStatus]
    return {"total": sum(rows.values()), "by_status": by_status}


# ------------------------------------------------------------------ FabricRoll.getQrCode()
def qr_svg(roll_code: str) -> str:
    """QR code that encodes exactly the roll code, error correction level M.
    The same roll always produces the same QR content, so reprints match."""
    import segno
    qr = segno.make_qr(roll_code, error="m")
    buf = io.BytesIO()
    qr.save(buf, kind="svg", scale=8, border=4, xmldecl=False, svgns=True, nl=False)
    return buf.getvalue().decode("utf-8")
