"""Quality and Grading: QUALITY_RULES, POINT_RULE, GRADE_LIMIT, DEFECT_TYPE and RESULT
(SRDS Table 5.7). DEFECT_TYPE belongs to the Inspection Records package but is kept
here as reference data for the point rules.

RESULT is created now because FabricRoll.canInspect() and the roll inventory read
the latest result; rows are only written by grading (UC-22) in semester 8.
REVIEW, LABEL_CHANGE and REPORT follow in semester 8.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.access_control.models import User
from app.data_access.db import Base, utcnow

SEVERITIES = "('Minor','Major','Critical')"


class DefectType(Base):
    __tablename__ = "defect_type"
    defect_type_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)


class QualityRules(Base):
    """One version of the rules. Versions are only ever added, never changed or deleted."""
    __tablename__ = "quality_rules"
    __table_args__ = (
        CheckConstraint(f"alert_severity IN {SEVERITIES}", name="alert_severity"),
        CheckConstraint("min_confidence >= 0 AND min_confidence <= 1", name="min_confidence"),
    )

    rules_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    min_confidence: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    borderline_range: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    alert_severity: Mapped[str] = mapped_column(String(10), nullable=False)
    max_defect_rate: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    length_margin_m: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    created_by: Mapped[int] = mapped_column(ForeignKey("user.user_id"), nullable=False)

    created_by_user: Mapped[User] = relationship(lazy="joined")
    point_rules: Mapped[list[PointRuleRow]] = relationship(
        lazy="selectin", order_by="PointRuleRow.point_rule_id")
    grade_limits: Mapped[list[GradeLimitRow]] = relationship(
        lazy="selectin", order_by="GradeLimitRow.grade_limit_id")


class PointRuleRow(Base):
    __tablename__ = "point_rule"
    __table_args__ = (CheckConstraint(f"severity IN {SEVERITIES}", name="severity"),)

    point_rule_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    min_size_cm: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    max_size_cm: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    severity: Mapped[str] = mapped_column(String(10), nullable=False)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    rules_id: Mapped[int] = mapped_column(ForeignKey("quality_rules.rules_id"), nullable=False, index=True)
    defect_type_id: Mapped[int] = mapped_column(ForeignKey("defect_type.defect_type_id"), nullable=False)

    defect_type: Mapped[DefectType] = relationship(lazy="joined")


class GradeLimitRow(Base):
    __tablename__ = "grade_limit"
    grade_limit_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    grade: Mapped[str] = mapped_column(String(10), nullable=False)
    max_points: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)   # points per 100 m
    rules_id: Mapped[int] = mapped_column(ForeignKey("quality_rules.rules_id"), nullable=False, index=True)


class Result(Base):
    __tablename__ = "result"
    __table_args__ = (
        CheckConstraint("status IN ('Accepted','Rejected','NeedsReview','Incomplete')", name="status"),
    )

    result_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    total_points: Mapped[int] = mapped_column(Integer, nullable=False)
    grade: Mapped[str | None] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    review_reason: Mapped[str | None] = mapped_column(Text)
    graded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspection.inspection_id"), unique=True, nullable=False)
    rules_id: Mapped[int] = mapped_column(ForeignKey("quality_rules.rules_id"), nullable=False)
