from decimal import Decimal as D

from app.quality_grading.domain import GradeLimit, PointRule, QualityRulesDraft


def draft(**over):
    base = dict(
        point_rules=[PointRule(1, D("0"), D("7.5"), "Minor", 1), PointRule(1, D("7.5"), D("15"), "Major", 2),
                     PointRule(2, D("0"), D("10"), "Minor", 1)],
        grade_limits=[GradeLimit("A", D("20")), GradeLimit("B", D("30")), GradeLimit("C", D("40"))],
        min_confidence=D("0.6"), borderline_range=D("2"), alert_severity="Critical",
        max_defect_rate=D("5"), length_margin_m=D("1"), known_defect_type_ids={1, 2})
    base.update(over)
    return QualityRulesDraft(**base)


def fields(d):
    return {i.field for i in d.check()}


def test_valid_rules_pass():
    assert draft().check() == []


def test_touching_ranges_are_not_overlapping():
    assert draft(point_rules=[PointRule(1, D("0"), D("5"), "Minor", 1),
                              PointRule(1, D("5"), D("10"), "Major", 2)]).check() == []


def test_overlapping_ranges_rejected():
    d = draft(point_rules=[PointRule(1, D("0"), D("8"), "Minor", 1), PointRule(1, D("7.5"), D("15"), "Major", 2)])
    issues = d.check()
    assert len(issues) == 1 and "overlaps" in issues[0].message and issues[0].field == "point_rules[1].min_size_cm"


def test_same_range_for_different_types_is_fine():
    assert draft(point_rules=[PointRule(1, D("0"), D("8"), "Minor", 1), PointRule(2, D("0"), D("8"), "Minor", 1)]).check() == []


def test_empty_or_reversed_range_rejected():
    assert "point_rules[0].max_size_cm" in fields(draft(point_rules=[PointRule(1, D("5"), D("5"), "Minor", 1)]))
    assert "point_rules[0].max_size_cm" in fields(draft(point_rules=[PointRule(1, D("9"), D("2"), "Minor", 1)]))


def test_grade_limits_out_of_order_rejected():
    f = fields(draft(grade_limits=[GradeLimit("A", D("30")), GradeLimit("B", D("20"))]))
    assert "grade_limits[1].max_points_per_100m" in f


def test_equal_grade_limits_rejected():
    assert fields(draft(grade_limits=[GradeLimit("A", D("20")), GradeLimit("B", D("20"))]))


def test_duplicate_grade_rejected():
    assert "grade_limits[1].grade" in fields(draft(grade_limits=[GradeLimit("A", D("20")), GradeLimit("a", D("30"))]))


def test_min_confidence_bounds():
    assert "min_confidence" in fields(draft(min_confidence=D("1.01")))
    assert "min_confidence" in fields(draft(min_confidence=D("-0.01")))
    assert draft(min_confidence=D("0")).check() == []
    assert draft(min_confidence=D("1")).check() == []


def test_other_single_values():
    assert "alert_severity" in fields(draft(alert_severity="Severe"))
    assert "max_defect_rate" in fields(draft(max_defect_rate=D("0")))
    assert "borderline_range" in fields(draft(borderline_range=D("-1")))
    assert "length_margin_m" in fields(draft(length_margin_m=D("-0.5")))


def test_missing_lists_rejected():
    f = fields(draft(point_rules=[], grade_limits=[]))
    assert {"point_rules", "grade_limits"} <= f


def test_unknown_defect_type_and_bad_values():
    f = fields(draft(point_rules=[PointRule(99, D("-1"), D("5"), "Huge", -2)]))
    assert {"point_rules[0].defect_type_id", "point_rules[0].min_size_cm",
            "point_rules[0].severity", "point_rules[0].points"} <= f


def test_all_errors_reported_together():
    d = draft(min_confidence=D("2"), alert_severity="x", grade_limits=[GradeLimit("A", D("30")), GradeLimit("B", D("10"))])
    assert len(d.check()) == 3
