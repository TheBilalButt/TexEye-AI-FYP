"""QualityRules.check() (UC-11) and the data types PointRule and GradeLimit (SRDS Table 5.5).

check() returns every problem it finds, each with the field it belongs to, so the
web form can show all errors at once (UC-11 exception 3a).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from app.common_types.enums import Severity

SEVERITIES = {s.value for s in Severity}


@dataclass(frozen=True)
class PointRule:
    defect_type_id: int
    min_size_cm: Decimal
    max_size_cm: Decimal
    severity: str
    points: int


@dataclass(frozen=True)
class GradeLimit:
    grade: str
    max_points_per_100m: Decimal


@dataclass(frozen=True)
class Issue:
    field: str
    message: str


@dataclass
class QualityRulesDraft:
    point_rules: list[PointRule]
    grade_limits: list[GradeLimit]           # listed from the best grade to the worst
    min_confidence: Decimal
    borderline_range: Decimal                # points per 100 m either side of a grade limit
    alert_severity: str
    max_defect_rate: Decimal                 # defects per 100 m (not a percentage)
    length_margin_m: Decimal
    known_defect_type_ids: set[int] = field(default_factory=set)

    def check(self) -> list[Issue]:
        issues: list[Issue] = []

        # --- point rules -------------------------------------------------------------
        if not self.point_rules:
            issues.append(Issue("point_rules", "At least one point rule is required."))
        for i, r in enumerate(self.point_rules):
            f = f"point_rules[{i}]"
            if self.known_defect_type_ids and r.defect_type_id not in self.known_defect_type_ids:
                issues.append(Issue(f"{f}.defect_type_id", "Unknown defect type."))
            if r.min_size_cm < 0:
                issues.append(Issue(f"{f}.min_size_cm", "Minimum size cannot be negative."))
            if r.max_size_cm <= r.min_size_cm:
                issues.append(Issue(f"{f}.max_size_cm", "Maximum size must be greater than the minimum size."))
            if r.severity not in SEVERITIES:
                issues.append(Issue(f"{f}.severity", "Severity must be Minor, Major or Critical."))
            if r.points < 0:
                issues.append(Issue(f"{f}.points", "Points cannot be negative."))

        # overlapping size ranges of the same defect type; ranges are [min, max)
        by_type: dict[int, list[tuple[int, PointRule]]] = {}
        for i, r in enumerate(self.point_rules):
            if r.max_size_cm > r.min_size_cm:
                by_type.setdefault(r.defect_type_id, []).append((i, r))
        for rules in by_type.values():
            rules.sort(key=lambda t: t[1].min_size_cm)
            for (ia, a), (ib, b) in zip(rules, rules[1:]):
                if b.min_size_cm < a.max_size_cm:
                    issues.append(Issue(
                        f"point_rules[{ib}].min_size_cm",
                        f"Size range {b.min_size_cm}–{b.max_size_cm} cm overlaps "
                        f"{a.min_size_cm}–{a.max_size_cm} cm for the same defect type."))

        # --- grade limits ------------------------------------------------------------
        if not self.grade_limits:
            issues.append(Issue("grade_limits", "At least one grade limit is required."))
        seen: set[str] = set()
        for i, g in enumerate(self.grade_limits):
            name = g.grade.strip()
            if not name:
                issues.append(Issue(f"grade_limits[{i}].grade", "Grade name is required."))
            elif name.upper() in seen:
                issues.append(Issue(f"grade_limits[{i}].grade", f"Grade {name} is listed twice."))
            seen.add(name.upper())
            if g.max_points_per_100m < 0:
                issues.append(Issue(f"grade_limits[{i}].max_points_per_100m", "Limit cannot be negative."))
        for i in range(1, len(self.grade_limits)):
            prev, cur = self.grade_limits[i - 1], self.grade_limits[i]
            if cur.max_points_per_100m <= prev.max_points_per_100m:
                issues.append(Issue(
                    f"grade_limits[{i}].max_points_per_100m",
                    f"Grade limits are out of order: {cur.grade} must allow more points than {prev.grade}."))

        # --- single values -----------------------------------------------------------
        if not (Decimal(0) <= self.min_confidence <= Decimal(1)):
            issues.append(Issue("min_confidence", "Minimum AI confidence must be between 0 and 1."))
        if self.borderline_range < 0:
            issues.append(Issue("borderline_range", "Borderline range cannot be negative."))
        if self.alert_severity not in SEVERITIES:
            issues.append(Issue("alert_severity", "Alert severity must be Minor, Major or Critical."))
        if self.max_defect_rate <= 0:
            issues.append(Issue("max_defect_rate", "Maximum defect rate must be greater than 0 defects per 100 m."))
        if self.length_margin_m < 0:
            issues.append(Issue("length_margin_m", "Length margin cannot be negative."))
        return issues
