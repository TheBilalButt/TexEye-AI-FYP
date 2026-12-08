"""TexEye AI on Streamlit Community Cloud.

One public link for every role. The screens call the same FastAPI back-end the web and mobile
apps use, in-process, so every permission check, validation rule and audit record is the same.
The database connection comes from Streamlit secrets (TEXEYE_DATABASE_URL), never from the repo.
"""
from __future__ import annotations

import os
import sys
import threading
from decimal import Decimal, InvalidOperation
from http.cookies import SimpleCookie
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

# Settings come from Streamlit secrets online, or from the environment / backend/.env locally.
def _load_secrets(items):
    for k, v in items:
        if hasattr(v, "items"):                      # a [section] in secrets.toml
            _load_secrets(v.items())
        elif isinstance(v, (str, int, float, bool)):
            key = k.strip().upper()
            if key in ("DATABASE_URL", "POSTGRES_URL"):
                key = "TEXEYE_DATABASE_URL"
            if key.startswith("TEXEYE_"):
                os.environ.setdefault(key, str(v).strip())


try:
    _load_secrets(st.secrets.items())
except Exception:  # no secrets file locally, or the secrets are not valid TOML
    pass
os.environ.setdefault("TEXEYE_ENVIRONMENT", "production")

st.set_page_config(page_title="TexEye AI", page_icon="🧵", layout="wide")

LABELS = {"InInspection": "In Inspection", "NeedsReview": "Needs Review", "StoppedEarly": "Stopped Early",
          "StatusChange": "Status Change", "ResultChange": "Result Change", "ReviewDecision": "Review Decision",
          "PlaceChange": "Place Change"}


def label(v):
    return LABELS.get(v, v) if v else "—"


# ------------------------------------------------------------------ API (in-process)
@st.cache_resource(show_spinner="Starting TexEye AI…")
def _client():
    from fastapi.testclient import TestClient

    from app.main import create_app
    return TestClient(create_app(), base_url="https://texeye.local")


_LOCK = threading.Lock()


class ApiError(Exception):
    def __init__(self, status, code, message, details=None):
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details or []


def call(method: str, path: str, body=None, params=None, token: str | None = None, raw=False):
    c = _client()
    headers = {"Accept": "application/json"}
    tok = token or st.session_state.get("token")
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    try:
        with _LOCK:  # one shared in-process client: one request at a time, never keep a cookie between users
            try:
                r = c.request(method, path, json=body, params=params, headers=headers)
            finally:
                c.cookies.clear()
    except Exception as e:  # noqa: BLE001
        raise ApiError(500, "SERVER_ERROR", "Something went wrong on the server. Please try again.") from e
    if raw:
        return r
    try:
        j = r.json()
    except ValueError:
        raise ApiError(r.status_code, "SERVER_ERROR", f"Unexpected server response ({r.status_code}).")
    if r.is_success and j.get("ok"):
        return j["data"]
    err = j.get("error") or {}
    if r.status_code == 401 and path != "/api/auth/sign-in":
        for k in ("token", "me"):
            st.session_state.pop(k, None)
    raise ApiError(r.status_code, err.get("code", "SERVER_ERROR"), err.get("message", "Something went wrong."),
                   err.get("details"))


def show_error(e: ApiError):
    st.error(e.message)
    for d in e.details:
        if d.get("message") and d.get("message") != e.message:
            st.caption(f"• {d.get('field') + ': ' if d.get('field') else ''}{d['message']}")


def can(perm: str) -> bool:
    me = st.session_state.get("me")
    return bool(me and perm in me["permissions"])


# ------------------------------------------------------------------ sign in / out
def sign_in_page():
    st.title("TexEye AI")
    st.caption("Fabric roll inspection · sign in with your TexEye AI account")
    with st.form("sign-in"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        go = st.form_submit_button("Sign In", type="primary", width="stretch")
    if go:
        if not username or not password:
            st.error("Enter your username and password.")
            return
        try:
            token = _sign_in(username.strip(), password)
        except ApiError as e:
            show_error(e)
            return
        try:
            me = call("GET", "/api/auth/me", token=token)
        except ApiError as e:
            show_error(e)
            return
        st.session_state.me = me
        st.session_state.token = token
        st.rerun()


def _sign_in(username, password) -> str:
    # Floor Operators use the "mobile" client, every other role the "web" client (UC-07).
    for client in ("web", "mobile"):
        r = call("POST", "/api/auth/sign-in", {"username": username, "password": password, "client": client},
                 raw=True, token="")
        j = r.json()
        if r.is_success and j.get("ok"):
            if j["data"].get("token"):
                return j["data"]["token"]
            ck = SimpleCookie()
            for h in r.headers.get_list("set-cookie"):
                ck.load(h)
            return ck["texeye_session"].value
        err = j.get("error") or {}
        if err.get("code") != "WRONG_APP":
            raise ApiError(r.status_code, err.get("code"), err.get("message", "Sign in failed."), err.get("details"))
    raise ApiError(403, "WRONG_APP", "This account cannot sign in here.")


def sign_out():
    try:
        call("POST", "/api/auth/sign-out", {})
    except ApiError:
        pass
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.rerun()


# ------------------------------------------------------------------ Floor Operator (UC-01, UC-02 1b)
def _read_qr(image) -> str | None:
    try:
        import cv2
        import numpy as np
    except ImportError:
        return None
    img = cv2.imdecode(np.frombuffer(image.getvalue(), np.uint8), cv2.IMREAD_COLOR)
    text, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    return text.strip() or None


def operator_page():
    st.header("Prepare Inspection")
    machines = call("GET", "/api/machines")
    if not machines:
        st.info("No inspection machines are set up yet.")
        return
    names = {m["name"]: m for m in machines}
    pick = st.selectbox("Inspection machine", list(names), key="machine_name")
    m = names[pick]
    c1, c2 = st.columns(2)
    c1.metric("Camera", m["devices"]["camera"]["label"])
    c2.metric("Encoder", m["devices"]["encoder"]["label"])

    cur = call("GET", "/api/inspections/current", params={"machine_id": m["machine_id"]})
    if cur:
        st.subheader("Current inspection")
        st.write(f"**Roll** {cur['roll_code']} · **Status** {cur['status_label']} · **Operator** {cur['operator_name']}")
        if cur.get("start_unavailable_reason"):
            st.caption(cur["start_unavailable_reason"])
        if cur["can_cancel"] and st.button("Cancel inspection", type="secondary"):
            try:
                call("POST", f"/api/inspections/{cur['inspection_id']}/cancel", {})
                st.success("Inspection cancelled.")
                st.rerun()
            except ApiError as e:
                show_error(e)
        return

    st.subheader("Scan a roll")
    tab_type, tab_cam = st.tabs(["Type roll code", "Scan QR with camera"])
    with tab_type:
        code = st.text_input("Roll code", key="typed_code", placeholder="e.g. R-20261208-0001")
    with tab_cam:
        shot = st.camera_input("Point the camera at the roll's QR label")
        if shot is not None:
            found = _read_qr(shot)
            if found:
                st.session_state.scanned = found
                st.success(f"Scanned: {found}")
            else:
                st.warning("No QR code found. Try again closer, or type the roll code.")
    code = (st.session_state.get("scanned") or code or "").strip()
    if not code:
        return
    try:
        chk = call("POST", "/api/inspections/check", {"roll_code": code, "machine_id": m["machine_id"]})
    except ApiError as e:
        show_error(e)
        return
    r = chk["roll"]
    st.write(f"**{r['roll_code']}** · Article {r['article_no']} · Lot {r['lot_no']} · "
             f"{r['length_m']} m × {r['width_cm']} cm · {r['status_label']}")
    for b in chk["blockers"]:
        st.warning(b["message"])
    if chk["can_prepare"] and st.button("Prepare inspection", type="primary"):
        try:
            call("POST", "/api/inspections", {"roll_code": code, "machine_id": m["machine_id"]})
            st.session_state.pop("scanned", None)
            st.success("Inspection prepared.")
            st.rerun()
        except ApiError as e:
            show_error(e)


# ------------------------------------------------------------------ Inventory Manager (UC-12)
def inventory_page():
    st.header("Fabric Rolls")
    stats = call("GET", "/api/rolls/stats")
    cols = st.columns(len(stats["by_status"]) + 1)
    cols[0].metric("Total rolls", stats["total"])
    for c, s in zip(cols[1:], stats["by_status"]):
        c.metric(s["status_label"], s["count"])

    if can("roll.register"):
        with st.expander("Register a new roll"):
            with st.form("register", clear_on_submit=True):
                a, b = st.columns(2)
                article = a.text_input("Article number")
                lot = b.text_input("Lot number")
                length = a.text_input("Length (m)")
                width = b.text_input("Width (cm)")
                if st.form_submit_button("Register roll", type="primary"):
                    try:
                        roll = call("POST", "/api/rolls", {"article_no": article, "lot_no": lot,
                                                           "length_m": length, "width_cm": width})
                        st.success(f"Roll {roll['roll_code']} registered.")
                        st.session_state.open_roll = roll["roll_code"]
                    except ApiError as e:
                        show_error(e)

    a, b = st.columns([3, 1])
    search = a.text_input("Search roll code, article or lot")
    statuses = [""] + [s["status"] for s in stats["by_status"]]
    status = b.selectbox("Status", statuses, format_func=lambda s: label(s) if s else "All")
    data = call("GET", "/api/rolls", params={"search": search or None, "status": status or None, "limit": 100})
    rows = [{"Roll code": r["roll_code"], "Article": r["article_no"], "Lot": r["lot_no"], "Length (m)": r["length_m"],
             "Width (cm)": r["width_cm"], "Status": r["status_label"], "Result": r["result_label"] or "—",
             "Added": r["added_at"][:16].replace("T", " "), "Added by": r["added_by_name"]} for r in data["items"]]
    st.caption(f"{data['total']} roll(s)")
    if rows:
        st.dataframe(rows, width="stretch", hide_index=True)
        codes = [r["roll_code"] for r in data["items"]]
        default = codes.index(st.session_state["open_roll"]) if st.session_state.get("open_roll") in codes else 0
        roll_detail(st.selectbox("Open roll", codes, index=default))


def roll_detail(code: str):
    r = call("GET", f"/api/rolls/{code}")
    st.subheader(f"Roll {r['roll_code']}")
    a, b = st.columns([2, 1])
    with a:
        st.write(f"Article **{r['article_no']}** · Lot **{r['lot_no']}** · {r['length_m']} m × {r['width_cm']} cm")
        st.write(f"Status **{r['status_label']}** · Result **{r['result_label'] or '—'}**")
        hist = [{"When": h["changed_at"][:16].replace("T", " "), "Change": h["type_label"],
                 "From": h["old_value_label"] or "—", "To": h["new_value_label"] or "—", "By": h["changed_by_name"]}
                for h in r["history"]]
        if hist:
            st.dataframe(hist, width="stretch", hide_index=True)
    with b:
        qr = call("GET", f"/api/rolls/{code}/qr.svg", raw=True)
        if qr.is_success:
            st.markdown(f'<div style="background:#fff;padding:8px;width:180px">{qr.text}</div>',
                        unsafe_allow_html=True)
            st.download_button("Download QR label (SVG)", qr.content, f"{code}.svg", "image/svg+xml")


# ------------------------------------------------------------------ Quality Inspector (UC-11)
def quality_page():
    st.header("Quality Rules")
    rules = call("GET", "/api/quality-rules/current")
    if not rules:
        st.info("No quality rules have been saved yet.")
        return
    if not rules["values_confirmed"]:
        st.warning("Demonstration values. Defect types, points and grade limits are To Be Confirmed with the mill.")
    st.caption(f"Version {rules['version']} · from {rules['start_date'][:10]} · by {rules['created_by_name']}")
    a, b, c, d, e = st.columns(5)
    a.metric("Min AI confidence", rules["min_confidence"])
    b.metric("Borderline range", rules["borderline_range"])
    c.metric("Alert severity", rules["alert_severity"])
    d.metric("Max defect rate", rules["max_defect_rate"])
    e.metric("Length margin (m)", rules["length_margin_m"])

    st.subheader("Grade limits (points per 100 m)")
    grades = st.data_editor([{"Grade": g["grade"], "Max points per 100 m": float(g["max_points_per_100m"])}
                             for g in rules["grade_limits"]], disabled=not can("rules.edit"),
                            hide_index=True, key="grades")
    st.subheader("Point rules")
    points = st.data_editor([{"Defect type": p.get("defect_type_name"), "Min size (cm)": float(p["min_size_cm"]),
                              "Max size (cm)": float(p["max_size_cm"]), "Severity": p["severity"],
                              "Points": p["points"], "_id": p["defect_type_id"]} for p in rules["point_rules"]],
                            disabled=not can("rules.edit") or ["Defect type", "_id"], hide_index=True,
                            column_config={"_id": None,
                                           "Severity": st.column_config.SelectboxColumn(
                                               options=["Minor", "Major", "Critical"])},
                            key="points", width="stretch")
    if can("rules.edit") and st.button("Save as new version", type="primary"):
        def dec(x):
            try:
                return str(Decimal(str(x)))
            except InvalidOperation:
                return str(x)
        body = {"base_version": rules["version"], "min_confidence": rules["min_confidence"],
                "borderline_range": rules["borderline_range"], "alert_severity": rules["alert_severity"],
                "max_defect_rate": rules["max_defect_rate"], "length_margin_m": rules["length_margin_m"],
                "grade_limits": [{"grade": g["Grade"], "max_points_per_100m": dec(g["Max points per 100 m"])}
                                 for g in grades],
                "point_rules": [{"defect_type_id": p["_id"], "min_size_cm": dec(p["Min size (cm)"]),
                                 "max_size_cm": dec(p["Max size (cm)"]), "severity": p["Severity"],
                                 "points": int(p["Points"])} for p in points]}
        try:
            new = call("POST", "/api/quality-rules", body)
            st.success(f"Saved as version {new['version']}.")
        except ApiError as e:
            show_error(e)

    with st.expander("Earlier versions"):
        for v in call("GET", "/api/quality-rules/versions"):
            st.write(f"Version {v['version']} · {v['start_date'][:10]} · {v['created_by_name']}")


# ------------------------------------------------------------------ Production Manager (UC-08 foundation)
def production_page():
    st.header("Production Dashboard")
    d = call("GET", "/api/dashboard/production")
    (st.success if d["available"] else st.info)(d["message"])


# ------------------------------------------------------------------ Administrator (UC-05)
def admin_page():
    st.header("Users")
    s = call("GET", "/api/users/stats")
    a, b, c = st.columns(3)
    a.metric("Total", s["total"])
    b.metric("Active", s["active"])
    c.metric("Deactivated", s["deactivated"])
    roles = call("GET", "/api/users/roles")
    role_ids = {r["name"]: r["role_id"] for r in roles}

    with st.expander("Add a user"):
        with st.form("new-user", clear_on_submit=True):
            x, y = st.columns(2)
            name = x.text_input("Full name")
            username = y.text_input("Username")
            pw = x.text_input("First password", type="password")
            role = y.selectbox("Role", list(role_ids))
            if st.form_submit_button("Create user", type="primary"):
                try:
                    u = call("POST", "/api/users", {"name": name, "username": username, "password": pw,
                                                    "role_id": role_ids[role]})
                    st.success(f"User {u['username']} created.")
                except ApiError as e:
                    show_error(e)

    users = call("GET", "/api/users")
    st.dataframe([{"Name": u["name"], "Username": u["username"], "Role": u["role_name"],
                   "Active": "Yes" if u["is_active"] else "No"} for u in users],
                 width="stretch", hide_index=True)
    me = st.session_state.me
    others = {f"{u['name']} ({u['username']})": u for u in users if u["user_id"] != me["user_id"]}
    if not others:
        return
    st.subheader("Change a user")
    u = others[st.selectbox("User", list(others))]
    x, y = st.columns(2)
    new_role = x.selectbox("Role", list(role_ids), index=list(role_ids).index(u["role_name"]))
    if x.button("Save role"):
        try:
            call("PUT", f"/api/users/{u['user_id']}/role", {"role_id": role_ids[new_role]})
            st.success("Role saved.")
            st.rerun()
        except ApiError as e:
            show_error(e)
    if u["is_active"] and y.button("Deactivate user"):
        try:
            call("POST", f"/api/users/{u['user_id']}/deactivate", {})
            st.success("User deactivated.")
            st.rerun()
        except ApiError as e:
            show_error(e)


# ------------------------------------------------------------------ every role (UC-29)
def password_page():
    st.header("Change Password")
    with st.form("pw", clear_on_submit=True):
        cur = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        conf = st.text_input("Confirm new password", type="password")
        if st.form_submit_button("Change password", type="primary"):
            try:
                call("POST", "/api/auth/change-password",
                     {"current_password": cur, "new_password": new, "confirm_password": conf})
                st.success("Password changed.")
            except ApiError as e:
                show_error(e)


# ------------------------------------------------------------------ main
def main():
    if not os.environ.get("TEXEYE_DATABASE_URL"):
        st.error("The database is not configured. Add TEXEYE_DATABASE_URL to the app's secrets.")
        st.caption('In Streamlit: Manage app → Settings → Secrets. Paste one line: TEXEYE_DATABASE_URL = "postgresql://…" '
                   "(with the quotes), then Save.")
        return
    if not st.session_state.get("token") or not st.session_state.get("me"):
        for k in ("token", "me"):
            st.session_state.pop(k, None)
        sign_in_page()
        return
    me = st.session_state.me
    pages = []
    if can("inspection.prepare"):
        pages.append(("Prepare Inspection", operator_page))
    if can("roll.view"):
        pages.append(("Fabric Rolls", inventory_page))
    if can("rules.view"):
        pages.append(("Quality Rules", quality_page))
    if can("dashboard.view"):
        pages.append(("Production Dashboard", production_page))
    if can("user.manage"):
        pages.append(("Users", admin_page))
    pages.append(("Change Password", password_page))
    with st.sidebar:
        st.markdown("### TexEye AI")
        st.write(f"**{me['name']}**  \n{me['role_name']}")
        choice = st.radio("Go to", [p[0] for p in pages], label_visibility="collapsed")
        if st.button("Sign Out", width="stretch"):
            sign_out()
    try:
        dict(pages)[choice]()
    except ApiError as e:
        if e.status == 401:
            st.warning("Your session has ended. Please sign in again.")
            if st.button("Sign in again"):
                st.rerun()
        else:
            show_error(e)


main()
