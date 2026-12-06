"""End-to-end API tests for the phase 1 use cases (acceptance list, brief section 16)."""
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.inspection_records.models import Inspection
from app.quality_grading.models import Result

from .conftest import PW, mobile_token, role_id, web


# ============================================================== UC-07 / UC-28 / UC-29
def test_valid_and_invalid_sign_in(client):
    ok = client.post("/api/auth/sign-in", json={"username": "admin", "password": PW, "client": "web"})
    assert ok.status_code == 200 and ok.json()["data"]["user"]["role_name"] == "Administrator"
    # The session cookie is now set, so (like the real web client) send the CSRF header on later writes.
    client.headers["X-TexEye-Client"] = "web"
    bad_pw = client.post("/api/auth/sign-in", json={"username": "admin", "password": "nope", "client": "web"})
    no_user = client.post("/api/auth/sign-in", json={"username": "ghost", "password": PW, "client": "web"})
    assert bad_pw.status_code == no_user.status_code == 401
    assert bad_pw.json()["error"]["message"] == no_user.json()["error"]["message"]     # generic message


def test_required_fields(client):
    r = client.post("/api/auth/sign-in", json={"username": "", "password": "", "client": "web"})
    assert r.status_code == 422 and r.json()["ok"] is False


def test_operator_only_on_mobile_office_only_on_web(client):
    r = client.post("/api/auth/sign-in", json={"username": "op1", "password": PW, "client": "web"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "WRONG_APP"
    r = client.post("/api/auth/sign-in", json={"username": "qi", "password": PW, "client": "mobile"})
    assert r.status_code == 403
    assert "token" in client.post("/api/auth/sign-in", json={"username": "op1", "password": PW,
                                                               "client": "mobile"}).json()["data"]


def test_deactivated_account_rejected_and_sessions_ended(client, make_client):
    op = make_client()
    h = mobile_token(op, "op1")
    assert op.get("/api/auth/me", headers=h).status_code == 200
    admin = web(client, "admin")
    uid = [u for u in admin.get("/api/users").json()["data"] if u["username"] == "op1"][0]["user_id"]
    assert admin.post(f"/api/users/{uid}/deactivate").json()["data"]["is_active"] is False
    assert op.get("/api/auth/me", headers=h).status_code == 401                         # existing session ended
    r = op.post("/api/auth/sign-in", json={"username": "op1", "password": PW, "client": "mobile"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_sign_out_blocks_further_access(client):
    h = mobile_token(client, "op1")
    assert client.post("/api/auth/sign-out", headers=h).status_code == 200
    assert client.get("/api/auth/me", headers=h).status_code == 401
    assert client.get("/api/machines", headers=h).status_code == 401


def test_web_sign_out_clears_cookie(client):
    c = web(client, "qi")
    assert c.get("/api/auth/me").status_code == 200
    assert c.post("/api/auth/sign-out").status_code == 200
    assert c.get("/api/auth/me").status_code == 401


def test_cookie_write_without_csrf_header_rejected(client):
    c = web(client, "qi")
    del c.headers["X-TexEye-Client"]
    assert c.post("/api/auth/sign-out").status_code == 403


def test_change_password(client):
    c = web(client, "pm")
    bad = c.post("/api/auth/change-password", json={"current_password": "wrong", "new_password": "New-Pass-22",
                                                    "confirm_password": "Mismatch-22"})
    fields = {d["field"] for d in bad.json()["error"]["details"]}
    assert bad.status_code == 422 and {"current_password", "confirm_password"} <= fields
    short = c.post("/api/auth/change-password", json={"current_password": PW, "new_password": "short",
                                                      "confirm_password": "short"})
    assert short.status_code == 422
    good = c.post("/api/auth/change-password", json={"current_password": PW, "new_password": "New-Pass-22",
                                                     "confirm_password": "New-Pass-22"})
    assert good.status_code == 200
    c.post("/api/auth/sign-out")
    assert c.post("/api/auth/sign-in", json={"username": "pm", "password": PW, "client": "web"}).status_code == 401
    assert c.post("/api/auth/sign-in", json={"username": "pm", "password": "New-Pass-22",
                                             "client": "web"}).status_code == 200


# ============================================================== UC-05
def test_create_user_and_duplicate_username(client, engine):
    a = web(client, "admin")
    rid = role_id(engine, "Floor Operator")
    r = a.post("/api/users", json={"name": "Bilal Butt", "username": "bilal", "password": "Floor-Op-77", "role_id": rid})
    assert r.status_code == 201 and r.json()["data"]["role_name"] == "Floor Operator"
    dup = a.post("/api/users", json={"name": "Other", "username": "BILAL", "password": "Floor-Op-77", "role_id": rid})
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "USERNAME_TAKEN"


def test_change_role_and_stats(client, engine):
    a = web(client, "admin")
    uid = [u for u in a.get("/api/users").json()["data"] if u["username"] == "pm"][0]["user_id"]
    r = a.put(f"/api/users/{uid}/role", json={"role_id": role_id(engine, "Quality Inspector")})
    assert r.json()["data"]["role_name"] == "Quality Inspector"
    s = a.get("/api/users/stats").json()["data"]
    assert s["total"] == 6 and s["active"] == 6 and s["deactivated"] == 0


def test_admin_cannot_deactivate_self(client):
    a = web(client, "admin")
    me = a.get("/api/auth/me").json()["data"]
    assert a.post(f"/api/users/{me['user_id']}/deactivate").status_code == 403


def test_users_never_deleted(client):
    a = web(client, "admin")
    assert a.delete("/api/users/1").status_code in (404, 405)


def test_filter_users(client, engine):
    a = web(client, "admin")
    ops = a.get("/api/users", params={"role_id": role_id(engine, "Floor Operator")}).json()["data"]
    assert {u["username"] for u in ops} == {"op1", "op2"}
    assert [u["username"] for u in a.get("/api/users", params={"search": "inv"}).json()["data"]] == ["inv"]


# ============================================================== backend authorisation
def test_unauthorised_roles_rejected(client):
    assert client.get("/api/users").status_code == 401                                # not signed in
    inv = web(client, "inv")
    assert inv.get("/api/users").status_code == 403
    assert inv.post("/api/quality-rules", json={}).status_code in (403, 422)
    h = mobile_token(client, "op1")
    assert client.post("/api/rolls", headers=h, json={"article_no": "A", "lot_no": "L", "length_m": 1,
                                                       "width_cm": 1}).status_code == 403


# ============================================================== UC-12
def register(c, **over):
    body = {"article_no": "ART-100", "lot_no": "LOT-7", "length_m": "120.50", "width_cm": "160"}
    body.update(over)
    return c.post("/api/rolls", json=body)


def test_register_roll_creates_history_in_one_transaction(client):
    inv = web(client, "inv")
    r = register(inv)
    assert r.status_code == 201
    d = r.json()["data"]
    assert d["status"] == "Registered" and d["result"] is None
    assert d["roll_code"].startswith("TX-")
    assert [h["type"] for h in d["history"]] == ["Registration"]
    assert d["history"][0]["new_value"] == "Registered"


def test_invalid_registration_saves_nothing(client):
    inv = web(client, "inv")
    for bad in ({"length_m": "0"}, {"width_cm": "-2"}, {"article_no": ""}, {"lot_no": "  "}):
        assert register(inv, **bad).status_code == 422
    assert inv.get("/api/rolls").json()["data"]["total"] == 0


def test_roll_codes_unique(client):
    inv = web(client, "inv")
    codes = {register(inv).json()["data"]["roll_code"] for _ in range(5)}
    assert len(codes) == 5


def test_qr_label_encodes_roll_code(client):
    inv = web(client, "inv")
    code = register(inv).json()["data"]["roll_code"]
    r1, r2 = inv.get(f"/api/rolls/{code}/qr.svg"), inv.get(f"/api/rolls/{code}/qr.svg")
    assert r1.status_code == 200 and r1.headers["content-type"].startswith("image/svg+xml")
    assert r1.text == r2.text                                                       # reprint is identical


def test_inventory_search_and_filter(client):
    inv = web(client, "inv")
    register(inv, article_no="DENIM-1")
    register(inv, article_no="POPLIN-2")
    assert inv.get("/api/rolls", params={"search": "denim"}).json()["data"]["total"] == 1
    assert inv.get("/api/rolls", params={"status": "Registered"}).json()["data"]["total"] == 2
    assert inv.get("/api/rolls", params={"status": "Stored"}).json()["data"]["total"] == 0
    assert inv.get("/api/rolls", params={"status": "Bogus"}).status_code == 422
    assert inv.get("/api/rolls/stats").json()["data"]["total"] == 2


# ============================================================== UC-01 / UC-02 cancel
def setup_roll(client, make_client):
    inv = web(make_client(), "inv")
    return register(inv).json()["data"]["roll_code"]


def test_scan_prepare_cancel_flow(client, make_client):
    code = setup_roll(client, make_client)
    h = mobile_token(client, "op1")
    chk = client.post("/api/inspections/check", headers=h, json={"roll_code": code, "machine_id": 1}).json()["data"]
    assert chk["can_prepare"] and chk["roll"]["article_no"] == "ART-100"
    p = client.post("/api/inspections", headers=h, json={"roll_code": code, "machine_id": 1})
    assert p.status_code == 201
    insp = p.json()["data"]
    assert insp["status"] == "Ready" and insp["roll_status"] == "Registered" and insp["can_start"] is False
    # repeated scan shows the prepared inspection instead of failing
    again = client.post("/api/inspections/check", headers=h, json={"roll_code": code, "machine_id": 1}).json()["data"]
    assert again["already_prepared"]["inspection_id"] == insp["inspection_id"]
    # duplicate prepare is refused
    assert client.post("/api/inspections", headers=h, json={"roll_code": code, "machine_id": 1}).status_code == 409
    # cancel keeps the record and the roll status, and frees the machine
    c = client.post(f"/api/inspections/{insp['inspection_id']}/cancel", headers=h)
    assert c.json()["data"]["status"] == "Cancelled" and c.json()["data"]["roll_status"] == "Registered"
    assert client.post(f"/api/inspections/{insp['inspection_id']}/cancel", headers=h).status_code == 409
    assert client.post("/api/inspections", headers=h, json={"roll_code": code, "machine_id": 1}).status_code == 201


def test_unregistered_and_invalid_codes(client):
    h = mobile_token(client, "op1")
    r = client.post("/api/inspections/check", headers=h, json={"roll_code": "TX-20990101-0001", "machine_id": 1})
    assert r.status_code == 404 and r.json()["error"]["code"] == "ROLL_NOT_FOUND"
    r = client.post("/api/inspections/check", headers=h, json={"roll_code": "hello", "machine_id": 1})
    assert r.status_code == 422 and r.json()["error"]["code"] == "INVALID_ROLL_CODE"


def test_machine_busy_and_roll_elsewhere(client, make_client):
    a, b = setup_roll(client, make_client), setup_roll(client, make_client)
    h1, h2 = mobile_token(client, "op1"), mobile_token(make_client(), "op2")
    assert client.post("/api/inspections", headers=h1, json={"roll_code": a, "machine_id": 1}).status_code == 201
    busy = client.post("/api/inspections", headers=h2, json={"roll_code": b, "machine_id": 1})
    assert busy.status_code == 409 and busy.json()["error"]["code"] == "MACHINE_BUSY"
    elsewhere = client.post("/api/inspections", headers=h2, json={"roll_code": a, "machine_id": 2})
    assert elsewhere.status_code == 409 and elsewhere.json()["error"]["code"] == "ROLL_ALREADY_PREPARED"


def test_only_owner_can_cancel(client, make_client):
    code = setup_roll(client, make_client)
    h1, h2 = mobile_token(client, "op1"), mobile_token(make_client(), "op2")
    iid = client.post("/api/inspections", headers=h1, json={"roll_code": code, "machine_id": 1}).json()["data"]["inspection_id"]
    assert client.post(f"/api/inspections/{iid}/cancel", headers=h2).status_code == 403


def test_ineligible_roll_and_incomplete_reinspection(client, make_client, engine):
    code = setup_roll(client, make_client)
    h = mobile_token(client, "op1")
    iid = client.post("/api/inspections", headers=h, json={"roll_code": code, "machine_id": 1}).json()["data"]["inspection_id"]
    # Simulate what semester-8 grading will write: the inspection ended with a result.
    with Session(engine) as db:
        db.execute(text("UPDATE inspection SET status='Ended' WHERE inspection_id=:i"), {"i": iid})
        db.execute(text("UPDATE fabric_roll SET status='Inspected' WHERE roll_code=:c"), {"c": code})
        db.add(Result(total_points=3, grade="A", status="Accepted", inspection_id=iid, rules_id=_rules(db, engine)))
        db.commit()
    r = client.post("/api/inspections/check", headers=h, json={"roll_code": code, "machine_id": 1}).json()["data"]
    assert not r["can_prepare"] and r["blockers"][0]["code"] == "ROLL_ALREADY_INSPECTED"
    with Session(engine) as db:
        db.execute(text("UPDATE result SET status='Incomplete' WHERE inspection_id=:i"), {"i": iid})
        db.commit()
    p = client.post("/api/inspections", headers=h, json={"roll_code": code, "machine_id": 1})
    assert p.status_code == 201                                                        # re-inspection allowed
    with Session(engine) as db:                                                        # earlier record kept
        assert db.query(Inspection).count() == 2


def _rules(db, engine):
    from app.quality_grading.models import QualityRules
    r = db.query(QualityRules).first()
    if r:
        return r.rules_id
    from decimal import Decimal as D
    r = QualityRules(version=1, min_confidence=D("0.5"), borderline_range=D("1"), alert_severity="Critical",
                     max_defect_rate=D("5"), length_margin_m=D("1"), created_by=1)
    db.add(r)
    db.flush()
    return r.rules_id


# ============================================================== UC-11
def rules_body(**over):
    body = {"point_rules": [{"defect_type_id": 1, "min_size_cm": "0", "max_size_cm": "7.5", "severity": "Minor", "points": 1},
                            {"defect_type_id": 1, "min_size_cm": "7.5", "max_size_cm": "15", "severity": "Major", "points": 2}],
            "grade_limits": [{"grade": "A", "max_points_per_100m": "20"}, {"grade": "B", "max_points_per_100m": "30"}],
            "min_confidence": "0.6", "borderline_range": "2", "alert_severity": "Critical",
            "max_defect_rate": "5", "length_margin_m": "1"}
    body.update(over)
    return body


def test_quality_rules_versioning(client):
    qi = web(client, "qi")
    v1 = qi.post("/api/quality-rules", json=rules_body())
    assert v1.status_code == 201 and v1.json()["data"]["version"] == 1
    v2 = qi.post("/api/quality-rules", json=rules_body(base_version=1, min_confidence="0.7"))
    assert v2.json()["data"]["version"] == 2
    old = qi.get("/api/quality-rules/versions/1").json()["data"]
    assert old["min_confidence"] == "0.600" and old["is_current"] is False              # v1 preserved
    assert [v["version"] for v in qi.get("/api/quality-rules/versions").json()["data"]] == [2, 1]


def test_invalid_rules_rejected_and_not_saved(client):
    qi = web(client, "qi")
    bad = rules_body(min_confidence="1.5", grade_limits=[{"grade": "A", "max_points_per_100m": "30"},
                                                         {"grade": "B", "max_points_per_100m": "20"}])
    bad["point_rules"][1]["min_size_cm"] = "5"
    r = qi.post("/api/quality-rules", json=bad)
    assert r.status_code == 422 and r.json()["error"]["code"] == "RULES_INVALID"
    assert len(r.json()["error"]["details"]) == 3
    assert qi.get("/api/quality-rules/versions").json()["data"] == []


def test_stale_version_rejected(client):
    qi = web(client, "qi")
    qi.post("/api/quality-rules", json=rules_body())
    qi.post("/api/quality-rules", json=rules_body(base_version=1))
    assert qi.post("/api/quality-rules", json=rules_body(base_version=1)).status_code == 409


# ============================================================== UC-08 foundation
def test_production_dashboard_reports_not_available(client):
    pm = web(client, "pm")
    d = pm.get("/api/dashboard/production").json()["data"]
    assert d["available"] is False and d["defect_rate_unit"] == "defects per 100 m"
