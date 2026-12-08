"""Controlled development seed data.  Run:  python -m seed.seed  [--demo-accounts]

Creates (only if missing; safe to run again):
  * the five roles and their permissions (ROLE, ROLE_PERMISSION) — kept in sync
  * one Administrator, from TEXEYE_SEED_ADMIN_* environment variables
  * inspection machine records for development testing
  * DEMONSTRATION defect types and quality rules version 1 (To Be Confirmed with the mill)

It never creates fabric rolls, inspections or results: those come from the real workflow.
--demo-accounts also creates one account per other role (password from TEXEYE_SEED_DEMO_PASSWORD).
"""
from __future__ import annotations

import os
import sys
from decimal import Decimal as D

from sqlalchemy import select

import app.models  # noqa: F401
from app.access_control.models import Role, RolePermission, User
from app.access_control.passwords import hash_password, password_problems
from app.access_control.permissions import ROLE_PERMISSIONS, RoleName
from app.config import get_settings
from app.data_access.db import get_engine, utcnow
from app.machine_hardware.models import Machine
from app.quality_grading.domain import GradeLimit, PointRule, QualityRulesDraft
from app.quality_grading.models import DefectType, GradeLimitRow, PointRuleRow, QualityRules
from sqlalchemy.orm import Session

MACHINES = ["Inspection Machine 1", "Inspection Machine 2"]

# DEMONSTRATION VALUES ONLY — not approved mill standards (UC-11 special requirement).
DEMO_DEFECT_TYPES = ["Hole", "Stain", "Broken End", "Missing Pick", "Slub", "Oil Spot"]
# Size bands in the style of the common 4-point fabric inspection system.
DEMO_BANDS = [(D("0"), D("7.5"), "Minor", 1), (D("7.5"), D("15"), "Minor", 2),
              (D("15"), D("23"), "Major", 3), (D("23"), D("999"), "Critical", 4)]
DEMO_GRADES = [("A", D("20")), ("B", D("30")), ("C", D("40"))]


def _load_dotenv(path: str = ".env") -> None:
    """Read the TEXEYE_SEED_* lines of .env into os.environ (real environment variables win).
    Values are taken as written (a password may contain '#')."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("TEXEYE_SEED_") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()


def env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name) or default


def sync_roles(db: Session) -> dict[str, Role]:
    roles = {}
    for rn, perms in ROLE_PERMISSIONS.items():
        role = db.execute(select(Role).where(Role.name == rn.value)).scalar_one_or_none()
        if role is None:
            role = Role(name=rn.value)
            db.add(role)
            db.flush()
        have = {p.permission for p in role.permission_rows}
        for p in sorted(set(perms) - have):
            role.permission_rows.append(RolePermission(permission=p))
        for row in list(role.permission_rows):
            if row.permission not in perms:
                db.delete(row)
        roles[rn.value] = role
    db.flush()
    return roles


def ensure_user(db: Session, *, name: str, username: str, password: str, role: Role) -> User:
    u = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if u:
        print(f"  user {username!r} exists — unchanged")
        return u
    problems = password_problems(password, get_settings().password_min_length, username)
    if problems:
        sys.exit(f"Seed password for {username!r} not acceptable: {' '.join(problems)}")
    u = User(name=name, username=username, password_hash=hash_password(password), is_active=True,
             role_id=role.role_id)
    db.add(u)
    db.flush()
    print(f"  created {role.name}: {username}")
    return u


def main() -> None:
    demo = "--demo-accounts" in sys.argv
    admin_pw = env("TEXEYE_SEED_ADMIN_PASSWORD")
    if not admin_pw:
        sys.exit("Set TEXEYE_SEED_ADMIN_PASSWORD (in .env or the environment) before seeding.")
    with Session(get_engine()) as db:
        roles = sync_roles(db)
        print("roles and permissions synced")
        admin = ensure_user(db, name=env("TEXEYE_SEED_ADMIN_NAME", "System Administrator"),
                            username=env("TEXEYE_SEED_ADMIN_USERNAME", "admin"), password=admin_pw,
                            role=roles[RoleName.Administrator.value])
        for m in MACHINES:
            if not db.execute(select(Machine).where(Machine.name == m)).scalar_one_or_none():
                db.add(Machine(name=m))
                print(f"  machine {m!r} added")
        for t in DEMO_DEFECT_TYPES:
            if not db.execute(select(DefectType).where(DefectType.name == t)).scalar_one_or_none():
                db.add(DefectType(name=t))
        db.flush()

        if db.execute(select(QualityRules)).first() is None:
            types = list(db.execute(select(DefectType)).scalars())
            draft = QualityRulesDraft(
                point_rules=[PointRule(t.defect_type_id, lo, hi, sev, pts) for t in types for lo, hi, sev, pts in DEMO_BANDS],
                grade_limits=[GradeLimit(g, m) for g, m in DEMO_GRADES],
                min_confidence=D("0.600"), borderline_range=D("2.00"), alert_severity="Critical",
                max_defect_rate=D("5.00"), length_margin_m=D("1.00"),
                known_defect_type_ids={t.defect_type_id for t in types})
            assert not draft.check(), draft.check()
            r = QualityRules(version=1, min_confidence=draft.min_confidence, borderline_range=draft.borderline_range,
                             alert_severity=draft.alert_severity, max_defect_rate=draft.max_defect_rate,
                             length_margin_m=draft.length_margin_m, start_date=utcnow(), created_by=admin.user_id)
            db.add(r)
            db.flush()
            for p in draft.point_rules:
                db.add(PointRuleRow(rules_id=r.rules_id, defect_type_id=p.defect_type_id, min_size_cm=p.min_size_cm,
                                    max_size_cm=p.max_size_cm, severity=p.severity, points=p.points))
            for g in draft.grade_limits:
                db.add(GradeLimitRow(rules_id=r.rules_id, grade=g.grade, max_points=g.max_points_per_100m))
            print("  quality rules version 1 created (DEMONSTRATION values)")

        if demo:
            pw = env("TEXEYE_SEED_DEMO_PASSWORD")
            if not pw:
                sys.exit("Set TEXEYE_SEED_DEMO_PASSWORD to create demo accounts.")
            for rn, uname, name in [(RoleName.FloorOperator, "operator1", "Demo Floor Operator"),
                                    (RoleName.QualityInspector, "inspector1", "Demo Quality Inspector"),
                                    (RoleName.ProductionManager, "manager1", "Demo Production Manager"),
                                    (RoleName.InventoryManager, "inventory1", "Demo Inventory Manager")]:
                ensure_user(db, name=name, username=uname, password=pw, role=roles[rn.value])
        db.commit()
    print("seed complete")


if __name__ == "__main__":
    main()
