from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.common_types.enums import RollStatus, label
from app.inspection_records.domain import ActiveInspectionRef, can_cancel, prepare_blockers
from app.roll_inventory.domain import (
    can_inspect, make_roll_code, next_sequence, normalise_scanned_code)
from app.roll_inventory.schemas import RollRegisterIn


# ---------------------------------------------------------------- roll code (UC-12)
def test_roll_code_format_and_sequence():
    d = date(2026, 12, 6)
    assert make_roll_code(d, 1) == "TX-20261206-0001"
    assert next_sequence([]) == 1
    assert next_sequence(["TX-20261206-0001", "TX-20261206-0007", "TX-20261206-0003"]) == 8
    assert make_roll_code(d, next_sequence(["TX-20261206-0009"])) == "TX-20261206-0010"


def test_generated_codes_are_unique_in_sequence():
    d, used = date(2026, 12, 6), []
    for _ in range(50):
        used.append(make_roll_code(d, next_sequence(used)))
    assert len(set(used)) == 50


def test_scanned_code_normalised_or_rejected():
    assert normalise_scanned_code("  tx-20261206-0001 \n") == "TX-20261206-0001"
    assert normalise_scanned_code("https://example.com") is None
    assert normalise_scanned_code("") is None
    assert normalise_scanned_code("TX-2026-1") is None


# ---------------------------------------------------------------- registration validation (UC-12 2a)
def test_valid_registration():
    r = RollRegisterIn(article_no=" ART-100 ", lot_no="L7", length_m="120.5", width_cm="160")
    assert r.article_no == "ART-100" and r.length_m == Decimal("120.5")


@pytest.mark.parametrize("field,value", [
    ("article_no", ""), ("article_no", "   "), ("lot_no", ""),
    ("length_m", "0"), ("length_m", "-5"), ("length_m", "abc"),
    ("width_cm", "0"), ("width_cm", "-1"), ("length_m", "1.234"),
])
def test_invalid_registration_rejected(field, value):
    data = {"article_no": "ART-100", "lot_no": "L7", "length_m": "120", "width_cm": "160"}
    data[field] = value
    with pytest.raises(ValidationError):
        RollRegisterIn(**data)


def test_registration_has_no_extra_mandatory_fields():
    assert set(RollRegisterIn.model_fields) == {"article_no", "lot_no", "length_m", "width_cm"}


# ---------------------------------------------------------------- FabricRoll.canInspect (UC-01 3a)
def test_can_inspect_registered():
    assert can_inspect("Registered", None).ok


def test_can_inspect_incomplete_reinspection():
    assert can_inspect("Inspected", "Incomplete").ok


@pytest.mark.parametrize("status,result", [
    ("Inspected", "Accepted"), ("Inspected", "Rejected"), ("Inspected", "NeedsReview"),
    ("Inspected", None), ("InInspection", None), ("Stored", "Accepted"), ("Disposed", "Rejected"),
])
def test_cannot_inspect(status, result):
    e = can_inspect(status, result)
    assert not e.ok and e.code and e.message


# ---------------------------------------------------------------- prepare / cancel (UC-01, UC-02 1b)
BUSY = ActiveInspectionRef(9, "TX-20261206-0002", "Inspection Machine 1", "Ready")


def test_prepare_allowed_when_free():
    assert prepare_blockers(roll_status="Registered", latest_result=None, machine_active=None, roll_active=None) == []


def test_prepare_blocked_machine_busy():
    codes = [b.code for b in prepare_blockers(roll_status="Registered", latest_result=None,
                                              machine_active=BUSY, roll_active=None)]
    assert codes == ["MACHINE_BUSY"]


def test_prepare_blocked_roll_prepared_elsewhere():
    other = ActiveInspectionRef(10, "TX-20261206-0001", "Inspection Machine 2", "Ready")
    codes = [b.code for b in prepare_blockers(roll_status="Registered", latest_result=None,
                                              machine_active=None, roll_active=other)]
    assert codes == ["ROLL_ALREADY_PREPARED"]


def test_prepare_reports_all_reasons():
    codes = {b.code for b in prepare_blockers(roll_status="Stored", latest_result="Accepted",
                                              machine_active=BUSY, roll_active=None)}
    assert codes == {"ROLL_STORED", "MACHINE_BUSY"}


def test_only_ready_can_be_cancelled():
    assert can_cancel("Ready")
    for s in ("Running", "Ended", "Cancelled"):
        assert not can_cancel(s)


# ---------------------------------------------------------------- status labels (Section 9 of brief)
def test_labels_keep_internal_values():
    assert RollStatus.InInspection.value == "InInspection"
    assert label("InInspection") == "In Inspection"
    assert label("NeedsReview") == "Needs Review"
    assert label("Registered") == "Registered"
