"""Imports every model so that SQLAlchemy and Alembic see the whole schema."""
from app.access_control.models import AuthSession, Role, RolePermission, User  # noqa: F401
from app.inspection_records.models import Inspection  # noqa: F401
from app.machine_hardware.models import Machine  # noqa: F401
from app.quality_grading.models import (  # noqa: F401
    DefectType, GradeLimitRow, PointRuleRow, QualityRules, Result)
from app.roll_inventory.models import FabricRoll, RollHistory  # noqa: F401
