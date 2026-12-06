from datetime import datetime, timedelta, timezone

from app.access_control.passwords import hash_password, password_problems, verify_password
from app.access_control.permissions import (
    ROLE_PERMISSIONS, Client, Perm, RoleName, can_do, client_for_role)
from app.access_control.session_tokens import new_token, session_state, token_digest


# ---------------------------------------------------------------- FR-ACC-02 / NFR-SEC-02
def test_hash_is_salted_and_verifies():
    h1, h2 = hash_password("Correct-Horse-1"), hash_password("Correct-Horse-1")
    assert h1 != h2                                  # random salt per password
    assert h1.startswith("scrypt$")
    assert "Correct-Horse-1" not in h1
    assert verify_password("Correct-Horse-1", h1)
    assert verify_password("Correct-Horse-1", h2)


def test_wrong_password_rejected():
    h = hash_password("Correct-Horse-1")
    assert not verify_password("correct-horse-1", h)
    assert not verify_password("", h)


def test_corrupt_hash_never_verifies():
    assert not verify_password("x", "not-a-hash")
    assert not verify_password("x", "bcrypt$1$2$3$4$5")


def test_password_rules():
    assert password_problems("short", 8)
    assert password_problems(" leading-space", 8)
    assert password_problems("operator1", 8, username="Operator1")
    assert password_problems("x" * 129, 8)
    assert password_problems("Good-Pass-9", 8, username="operator1") == []


# ---------------------------------------------------------------- Role.canDo / UC-07 client rule
def test_every_role_has_account_self():
    for perms in ROLE_PERMISSIONS.values():
        assert Perm.ACCOUNT_SELF in perms


def test_role_permissions_are_separated():
    op = ROLE_PERMISSIONS[RoleName.FloorOperator]
    inv = ROLE_PERMISSIONS[RoleName.InventoryManager]
    qi = ROLE_PERMISSIONS[RoleName.QualityInspector]
    admin = ROLE_PERMISSIONS[RoleName.Administrator]
    assert can_do(op, Perm.INSPECTION_PREPARE) and not can_do(op, Perm.USER_MANAGE)
    assert can_do(inv, Perm.ROLL_REGISTER) and not can_do(inv, Perm.RULES_EDIT)
    assert can_do(qi, Perm.RULES_EDIT) and not can_do(qi, Perm.ROLL_REGISTER)
    assert can_do(admin, Perm.USER_MANAGE) and not can_do(admin, Perm.ROLL_REGISTER)
    assert not can_do(ROLE_PERMISSIONS[RoleName.ProductionManager], Perm.RULES_EDIT)


def test_only_floor_operator_uses_mobile():
    assert client_for_role(RoleName.FloorOperator.value) == Client.mobile
    for rn in RoleName:
        if rn != RoleName.FloorOperator:
            assert client_for_role(rn.value) == Client.web


# ---------------------------------------------------------------- sessions (UC-28, NFR-SEC-04)
def test_token_digest_is_stable_and_not_token():
    token, digest = new_token()
    assert len(token) >= 40 and digest == token_digest(token) and token not in digest


def test_session_states():
    now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
    kw = dict(idle_minutes=30, absolute_hours=12)
    assert session_state(now=now, created_at=now - timedelta(hours=1), last_seen_at=now - timedelta(minutes=5),
                         revoked_at=None, **kw) == "active"
    assert session_state(now=now, created_at=now - timedelta(hours=1), last_seen_at=now - timedelta(minutes=31),
                         revoked_at=None, **kw) == "idle_expired"
    assert session_state(now=now, created_at=now - timedelta(hours=13), last_seen_at=now,
                         revoked_at=None, **kw) == "expired"
    assert session_state(now=now, created_at=now, last_seen_at=now, revoked_at=now, **kw) == "revoked"
