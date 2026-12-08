"""Reporting (UC-08) — phase 1 foundation only.

Daily totals (UC-26), reports (UC-25) and high-defect-rate notifications (UC-27) are
produced by inspections, grading and statistics that are built in semester 8. These
endpoints therefore report that the data is not available yet instead of returning
invented figures.
"""
from fastapi import APIRouter, Depends

from app.access_control.deps import CurrentUser, require
from app.access_control.permissions import Perm
from app.common_types.api import ok

router = APIRouter(prefix="/api/dashboard", tags=["Reporting"])

NOT_YET = "Available after live inspection, grading and statistics are implemented (next development phase)."


@router.get("/production", summary="UC-08 dashboard data (not yet produced in phase 1)")
def production(_: CurrentUser = Depends(require(Perm.DASHBOARD_VIEW))):
    return ok({
        "available": False,
        "message": NOT_YET,
        "defect_rate_unit": "defects per 100 m",
        "sections": {
            "totals": {"available": False, "source_use_case": "UC-26"},
            "result_distribution": {"available": False, "source_use_case": "UC-22"},
            "recent_reports": {"available": False, "source_use_case": "UC-25"},
            "notifications": {"available": False, "source_use_case": "UC-27"},
        },
    })
