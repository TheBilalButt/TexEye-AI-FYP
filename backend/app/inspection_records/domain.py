"""Inspection preparation and cancellation rules (UC-01, UC-02 alternative flow 1b)."""
from __future__ import annotations

from dataclasses import dataclass

from app.common_types.enums import InspectionStatus
from app.roll_inventory.domain import can_inspect


@dataclass(frozen=True)
class Reason:
    code: str
    message: str


@dataclass(frozen=True)
class ActiveInspectionRef:
    inspection_id: int
    roll_code: str
    machine_name: str
    status: str


def prepare_blockers(*, roll_status: str, latest_result: str | None,
                     machine_active: ActiveInspectionRef | None,
                     roll_active: ActiveInspectionRef | None) -> list[Reason]:
    """All reasons that stop Inspection.prepare(). Empty list = the inspection may be prepared.

    - FabricRoll.canInspect()
    - Machine.hasActiveInspection(): the machine has no Ready or Running inspection.
    - The same roll has no Ready or Running inspection on another machine
      (prevents duplicate active inspections of one physical roll).
    """
    reasons: list[Reason] = []
    elig = can_inspect(roll_status, latest_result)
    if not elig.ok:
        reasons.append(Reason(elig.code or "ROLL_NOT_ELIGIBLE", elig.message or "Roll cannot be inspected."))
    if machine_active is not None:
        reasons.append(Reason(
            "MACHINE_BUSY",
            f"{machine_active.machine_name} already has a {machine_active.status.lower()} inspection "
            f"(roll {machine_active.roll_code})."))
    if roll_active is not None and (machine_active is None or roll_active.inspection_id != machine_active.inspection_id):
        reasons.append(Reason(
            "ROLL_ALREADY_PREPARED",
            f"Roll {roll_active.roll_code} already has a {roll_active.status.lower()} inspection on "
            f"{roll_active.machine_name}."))
    return reasons


def can_cancel(status: str) -> bool:
    """Inspection.cancel(): only a prepared (Ready) inspection can be cancelled in this phase."""
    return status == InspectionStatus.Ready.value
