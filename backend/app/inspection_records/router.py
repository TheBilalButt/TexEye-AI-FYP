from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.access_control.deps import CurrentUser, require
from app.access_control.permissions import Perm
from app.common_types.api import ok
from app.data_access.db import get_db
from app.inspection_records import service
from app.machine_hardware import service as machines

router = APIRouter(prefix="/api", tags=["Inspection Records"])


class ScanIn(BaseModel):
    roll_code: str = Field(min_length=1, max_length=64)
    machine_id: int


@router.get("/machines", summary="Inspection machines with honest device state")
def list_machines(_: CurrentUser = Depends(require(Perm.MACHINE_VIEW)), db: Session = Depends(get_db)):
    return ok([machines.machine_out(db, m) for m in machines.list_machines(db)])


@router.get("/machines/{machine_id}", summary="One machine, its device state and active inspection")
def get_machine(machine_id: int, _: CurrentUser = Depends(require(Perm.MACHINE_VIEW)),
                db: Session = Depends(get_db)):
    return ok(machines.machine_out(db, machines.get_machine(db, machine_id)))


@router.post("/inspections/check", summary="UC-01 steps 1–4: check a scanned roll (nothing saved)")
def check(body: ScanIn, current: CurrentUser = Depends(require(Perm.ROLL_SCAN)), db: Session = Depends(get_db)):
    return ok(service.check_roll(db, body.roll_code, body.machine_id, current.user))


@router.post("/inspections", status_code=201, summary="UC-01 steps 5–7: Inspection.prepare()")
def prepare(body: ScanIn, current: CurrentUser = Depends(require(Perm.INSPECTION_PREPARE)),
            db: Session = Depends(get_db)):
    return ok(service.inspection_out(service.prepare(db, body.roll_code, body.machine_id, current.user)))


@router.get("/inspections/current", summary="Active (Ready/Running) inspection on a machine")
def current(machine_id: int | None = None, cur: CurrentUser = Depends(require(Perm.MACHINE_VIEW)),
            db: Session = Depends(get_db)):
    i = service.current_for_operator(db, cur.user, machine_id)
    return ok(service.inspection_out(i) if i else None)


@router.post("/inspections/{inspection_id}/cancel", summary="UC-02 1b: Inspection.cancel()")
def cancel(inspection_id: int, current: CurrentUser = Depends(require(Perm.INSPECTION_CANCEL)),
           db: Session = Depends(get_db)):
    return ok(service.inspection_out(service.cancel(db, inspection_id, current.user)))
