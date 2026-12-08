"""Roles and permissions (Role.canDo, FR-ACC-04, NFR-SEC-01).

The permission list of each role is stored in ROLE_PERMISSION (multi-valued
attribute of ROLE). The constants below are the values the seed writes and the
names the API checks; the database copy is the one used at run time.
"""
from __future__ import annotations

from enum import Enum


class RoleName(str, Enum):
    FloorOperator = "Floor Operator"
    QualityInspector = "Quality Inspector"
    ProductionManager = "Production Manager"
    InventoryManager = "Inventory Manager"
    Administrator = "Administrator"


class Perm:
    # every role
    ACCOUNT_SELF = "account.self"                 # UC-28 Sign Out, UC-29 Change Password
    # Floor Operator (mobile)
    ROLL_SCAN = "roll.scan"                       # UC-01
    INSPECTION_PREPARE = "inspection.prepare"     # UC-01
    INSPECTION_CANCEL = "inspection.cancel"       # UC-02 alternative flow 1b
    MACHINE_VIEW = "machine.view"
    # Inventory Manager
    ROLL_REGISTER = "roll.register"               # UC-12
    ROLL_VIEW = "roll.view"
    # Quality Inspector
    RULES_VIEW = "rules.view"
    RULES_EDIT = "rules.edit"                     # UC-11
    # Production Manager / Quality Inspector
    DASHBOARD_VIEW = "dashboard.view"             # UC-08
    # Administrator
    USER_MANAGE = "user.manage"                   # UC-05


ROLE_PERMISSIONS: dict[RoleName, list[str]] = {
    RoleName.FloorOperator: [Perm.ACCOUNT_SELF, Perm.ROLL_SCAN, Perm.INSPECTION_PREPARE,
                             Perm.INSPECTION_CANCEL, Perm.MACHINE_VIEW],
    RoleName.QualityInspector: [Perm.ACCOUNT_SELF, Perm.RULES_VIEW, Perm.RULES_EDIT,
                                Perm.DASHBOARD_VIEW],
    RoleName.ProductionManager: [Perm.ACCOUNT_SELF, Perm.DASHBOARD_VIEW],
    RoleName.InventoryManager: [Perm.ACCOUNT_SELF, Perm.ROLL_REGISTER, Perm.ROLL_VIEW],
    RoleName.Administrator: [Perm.ACCOUNT_SELF, Perm.USER_MANAGE, Perm.MACHINE_VIEW],
}

# UC-07 special requirement: Floor Operators use the mobile app; the other roles use the web application.
MOBILE_ROLES = {RoleName.FloorOperator.value}


class Client(str, Enum):
    web = "web"
    mobile = "mobile"


def client_for_role(role_name: str) -> Client:
    return Client.mobile if role_name in MOBILE_ROLES else Client.web


def can_do(permissions: list[str] | set[str], action: str) -> bool:
    """Role.canDo(action)."""
    return action in permissions
