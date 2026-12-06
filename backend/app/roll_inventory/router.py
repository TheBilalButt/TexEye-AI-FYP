from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.access_control.deps import CurrentUser, require
from app.access_control.permissions import Perm
from app.common_types.api import ok
from app.common_types.enums import RollStatus
from app.common_types.errors import ValidationFailed
from app.data_access.db import get_db
from app.roll_inventory import service
from app.roll_inventory.schemas import RollRegisterIn

router = APIRouter(prefix="/api/rolls", tags=["Roll and Inventory"])


@router.get("/stats", summary="Inventory dashboard figures (from stored records)")
def stats(_: CurrentUser = Depends(require(Perm.ROLL_VIEW)), db: Session = Depends(get_db)):
    return ok(service.roll_stats(db))


@router.get("", summary="Fabric roll inventory: search and status filter")
def list_rolls(search: str | None = Query(None, max_length=60), status: str | None = None,
               limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
               _: CurrentUser = Depends(require(Perm.ROLL_VIEW)), db: Session = Depends(get_db)):
    if status and status not in {s.value for s in RollStatus}:
        raise ValidationFailed("INVALID_STATUS", "Unknown roll status.", [{"field": "status", "message": "Unknown"}])
    total, rows = service.list_rolls(db, search=search, status=status, limit=limit, offset=offset)
    return ok({"total": total, "items": [service.roll_out(db, r) for r in rows]})


@router.post("", status_code=201, summary="UC-12 Register Fabric Roll")
def register(body: RollRegisterIn, current: CurrentUser = Depends(require(Perm.ROLL_REGISTER)),
             db: Session = Depends(get_db)):
    roll = service.register_roll(db, body, current.user)
    return ok(service.roll_detail_out(db, roll))


@router.get("/{roll_code}", summary="Roll information and registration history")
def detail(roll_code: str, _: CurrentUser = Depends(require(Perm.ROLL_VIEW)), db: Session = Depends(get_db)):
    return ok(service.roll_detail_out(db, service.get_roll(db, roll_code)))


@router.get("/{roll_code}/qr.svg", summary="QR label image (FabricRoll.getQrCode)",
            response_class=Response, responses={200: {"content": {"image/svg+xml": {}}}})
def qr(roll_code: str, _: CurrentUser = Depends(require(Perm.ROLL_VIEW)), db: Session = Depends(get_db)):
    roll = service.get_roll(db, roll_code)
    return Response(service.qr_svg(roll.roll_code), media_type="image/svg+xml",
                    headers={"Cache-Control": "private, max-age=3600"})
