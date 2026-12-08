"""FabricRoll behaviour that does not need the database (SRDS 5.2.4, UC-01, UC-12)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from app.common_types.enums import ResultStatus, RollStatus

# Roll code format: TX-YYYYMMDD-NNNN (team decision; the SRDS leaves the format open).
ROLL_CODE_RE = re.compile(r"^TX-\d{8}-\d{4,6}$")


def make_roll_code(day: date, sequence: int) -> str:
    if sequence < 1:
        raise ValueError("sequence starts at 1")
    return f"TX-{day:%Y%m%d}-{sequence:04d}"


def roll_code_prefix(day: date) -> str:
    return f"TX-{day:%Y%m%d}-"


def next_sequence(existing_codes_today: list[str]) -> int:
    """Next free sequence number after the highest one already used today."""
    best = 0
    for code in existing_codes_today:
        try:
            best = max(best, int(code.rsplit("-", 1)[1]))
        except (IndexError, ValueError):
            continue
    return best + 1


def normalise_scanned_code(raw: str) -> str | None:
    """Clean a scanned or typed roll code. Returns None if it is not a TexEye roll code."""
    code = (raw or "").strip().upper()
    return code if ROLL_CODE_RE.match(code) else None


@dataclass(frozen=True)
class Eligibility:
    ok: bool
    code: str | None = None
    message: str | None = None


def can_inspect(status: str, latest_result: str | None) -> Eligibility:
    """FabricRoll.canInspect(): a roll can be inspected when it is Registered, or when it
    is Inspected and the latest result is Incomplete (UC-01 exception 3a)."""
    if status == RollStatus.Registered.value:
        return Eligibility(True)
    if status == RollStatus.Inspected.value and latest_result == ResultStatus.Incomplete.value:
        return Eligibility(True)
    if status == RollStatus.Inspected.value:
        return Eligibility(False, "ROLL_ALREADY_INSPECTED",
                           "This roll has already been inspected and its result is not Incomplete.")
    if status == RollStatus.InInspection.value:
        return Eligibility(False, "ROLL_IN_INSPECTION", "This roll is being inspected now.")
    if status == RollStatus.Stored.value:
        return Eligibility(False, "ROLL_STORED", "This roll is already stored and cannot be inspected.")
    if status == RollStatus.Disposed.value:
        return Eligibility(False, "ROLL_DISPOSED", "This roll has been disposed of.")
    return Eligibility(False, "ROLL_NOT_ELIGIBLE", "This roll cannot be inspected.")
