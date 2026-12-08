"""Quality and Grading services: UC-11 Configure Quality Rules.

Every valid save inserts a NEW QualityRules row with the next version number plus its
own point rules and grade limits. Earlier versions are never updated or deleted, so a
result can always be traced to the exact rules it was graded with (SRDS 4.3.3).
"""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access_control.models import User
from app.common_types.errors import Conflict, NotFound, ValidationFailed
from app.config import get_settings
from app.data_access.db import utcnow
from app.quality_grading.domain import GradeLimit, PointRule, QualityRulesDraft
from app.quality_grading.models import DefectType, GradeLimitRow, PointRuleRow, QualityRules


class PointRuleIn(BaseModel):
    defect_type_id: int
    min_size_cm: Decimal = Field(max_digits=7, decimal_places=2)
    max_size_cm: Decimal = Field(max_digits=7, decimal_places=2)
    severity: str
    points: int = Field(ge=-1000, le=1000)


class GradeLimitIn(BaseModel):
    grade: str = Field(min_length=1, max_length=10)
    max_points_per_100m: Decimal = Field(max_digits=7, decimal_places=2)


class QualityRulesIn(BaseModel):
    base_version: int | None = Field(None, description="Version the inspector edited; rejected if it is no longer current")
    point_rules: list[PointRuleIn] = Field(max_length=200)
    grade_limits: list[GradeLimitIn] = Field(max_length=20)
    min_confidence: Decimal = Field(max_digits=4, decimal_places=3)
    borderline_range: Decimal = Field(max_digits=7, decimal_places=2)
    alert_severity: str
    max_defect_rate: Decimal = Field(max_digits=7, decimal_places=2)
    length_margin_m: Decimal = Field(max_digits=7, decimal_places=2)


def defect_types(db: Session) -> list[DefectType]:
    return list(db.execute(select(DefectType).order_by(DefectType.name)).scalars())


def get_rules(db: Session, version: int | None = None) -> QualityRules | None:
    """Database.getRules(version [0..1]): a given version, or the version in use (the latest)."""
    q = select(QualityRules)
    q = q.where(QualityRules.version == version) if version is not None else q.order_by(QualityRules.version.desc())
    return db.execute(q.limit(1)).scalar_one_or_none()


def rules_out(r: QualityRules, current_version: int | None) -> dict:
    return {
        "rules_id": r.rules_id, "version": r.version, "is_current": r.version == current_version,
        "start_date": r.start_date.isoformat(), "created_by_name": r.created_by_user.name,
        "min_confidence": str(r.min_confidence), "borderline_range": str(r.borderline_range),
        "alert_severity": r.alert_severity, "max_defect_rate": str(r.max_defect_rate),
        "length_margin_m": str(r.length_margin_m),
        "point_rules": [{"defect_type_id": p.defect_type_id, "defect_type_name": p.defect_type.name,
                         "min_size_cm": str(p.min_size_cm), "max_size_cm": str(p.max_size_cm),
                         "severity": p.severity, "points": p.points} for p in r.point_rules],
        "grade_limits": [{"grade": g.grade, "max_points_per_100m": str(g.max_points)} for g in r.grade_limits],
        "values_confirmed": get_settings().quality_values_confirmed,
    }


def version_list(db: Session) -> list[dict]:
    rows = db.execute(select(QualityRules).order_by(QualityRules.version.desc())).scalars()
    return [{"version": r.version, "start_date": r.start_date.isoformat(), "created_by_name": r.created_by_user.name}
            for r in rows]


def save_new_version(db: Session, body: QualityRulesIn, by: User) -> QualityRules:
    """UC-11 steps 3–4: create a new QualityRules version, call check(), save it."""
    current = get_rules(db)
    current_version = current.version if current else 0
    if body.base_version is not None and body.base_version != current_version:
        raise Conflict("RULES_CHANGED", f"Version {current_version} was saved by someone else after you opened "
                                        f"the rules. Reload to see it before saving.")
    known = {t.defect_type_id for t in defect_types(db)}
    draft = QualityRulesDraft(
        point_rules=[PointRule(p.defect_type_id, p.min_size_cm, p.max_size_cm, p.severity, p.points)
                     for p in body.point_rules],
        grade_limits=[GradeLimit(g.grade.strip(), g.max_points_per_100m) for g in body.grade_limits],
        min_confidence=body.min_confidence, borderline_range=body.borderline_range,
        alert_severity=body.alert_severity, max_defect_rate=body.max_defect_rate,
        length_margin_m=body.length_margin_m, known_defect_type_ids=known)
    issues = draft.check()                                   # QualityRules.check()
    if issues:                                               # 3a: show the errors, do not save
        raise ValidationFailed("RULES_INVALID", "The rules are not valid and were not saved.",
                               [{"field": i.field, "message": i.message} for i in issues])
    rules = QualityRules(version=current_version + 1, min_confidence=body.min_confidence,
                         borderline_range=body.borderline_range, alert_severity=body.alert_severity,
                         max_defect_rate=body.max_defect_rate, length_margin_m=body.length_margin_m,
                         start_date=utcnow(), created_by=by.user_id)
    db.add(rules)
    try:
        db.flush()
        for p in draft.point_rules:
            db.add(PointRuleRow(rules_id=rules.rules_id, defect_type_id=p.defect_type_id, min_size_cm=p.min_size_cm,
                                max_size_cm=p.max_size_cm, severity=p.severity, points=p.points))
        for g in draft.grade_limits:
            db.add(GradeLimitRow(rules_id=rules.rules_id, grade=g.grade, max_points=g.max_points_per_100m))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("RULES_CHANGED", "Another version was saved at the same moment. Reload and try again.")
    db.expire(rules)                                         # reload with its point rules and grade limits
    return rules


def require_version(db: Session, version: int) -> QualityRules:
    r = get_rules(db, version)
    if r is None:
        raise NotFound("RULES_VERSION_NOT_FOUND", f"Quality rules version {version} does not exist.")
    return r


def count_versions(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(QualityRules)) or 0
