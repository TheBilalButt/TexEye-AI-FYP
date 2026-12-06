from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.access_control.deps import CurrentUser, require
from app.access_control.permissions import Perm
from app.common_types.api import ok
from app.config import get_settings
from app.data_access.db import get_db
from app.quality_grading import service
from app.quality_grading.service import QualityRulesIn

router = APIRouter(prefix="/api/quality-rules", tags=["Quality and Grading"])


@router.get("/defect-types", summary="Defect types (reference data, not editable in UC-11)")
def defect_types(_: CurrentUser = Depends(require(Perm.RULES_VIEW)), db: Session = Depends(get_db)):
    return ok({"values_confirmed": get_settings().quality_values_confirmed,
               "items": [{"defect_type_id": t.defect_type_id, "name": t.name} for t in service.defect_types(db)]})


@router.get("/current", summary="UC-11 step 1: the rules in use")
def current(_: CurrentUser = Depends(require(Perm.RULES_VIEW)), db: Session = Depends(get_db)):
    r = service.get_rules(db)
    return ok(service.rules_out(r, r.version) if r else None)


@router.get("/versions", summary="All saved versions, newest first")
def versions(_: CurrentUser = Depends(require(Perm.RULES_VIEW)), db: Session = Depends(get_db)):
    return ok(service.version_list(db))


@router.get("/versions/{version}", summary="One saved version (read-only)")
def version(version: int, _: CurrentUser = Depends(require(Perm.RULES_VIEW)), db: Session = Depends(get_db)):
    cur = service.get_rules(db)
    return ok(service.rules_out(service.require_version(db, version), cur.version if cur else None))


@router.post("", status_code=201, summary="UC-11 steps 3–4: save a new version")
def save(body: QualityRulesIn, current: CurrentUser = Depends(require(Perm.RULES_EDIT)),
         db: Session = Depends(get_db)):
    r = service.save_new_version(db, body, current.user)
    return ok(service.rules_out(r, r.version))
