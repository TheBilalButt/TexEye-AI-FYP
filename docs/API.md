# API documentation (phase 1)

Base path `/api`. JSON in and out. The live, generated reference (with every schema) is at
`/docs` (Swagger UI) and `/openapi.json` when the back-end is running.

## Conventions

**Envelope**

```json
{ "ok": true,  "data": { } }
{ "ok": false, "error": { "code": "USERNAME_TAKEN", "message": "This username is already used. Nothing was saved.",
                          "details": [ { "field": "username", "message": "Username already used." } ] } }
```

**Authentication**

| Client | How the session token travels |
|---|---|
| Web | `HttpOnly; SameSite=Strict` cookie `texeye_session` (path `/api`). Writes must also send `X-TexEye-Client: web` (CSRF guard). |
| Mobile | `Authorization: Bearer <token>` (token returned by sign-in, stored in Android-encrypted SecureStore). |

Only a SHA-256 digest of each token is stored (`auth_session`). Sessions end on sign-out, after
`TEXEYE_SESSION_IDLE_MINUTES` without activity, after `TEXEYE_SESSION_ABSOLUTE_HOURS`, when the
user is deactivated, when their role changes, and (other devices) when the password changes.

**Status codes**: 200/201 success · 401 not signed in / session ended · 403 role not allowed ·
404 not found · 409 conflict (duplicate, busy machine, stale version) · 422 validation · 500 server error.

## Endpoints

| Method and path | Permission | Use case | Notes |
|---|---|---|---|
| `POST /api/auth/sign-in` | public | UC-07 | body `{username, password, client: "web"\|"mobile"}`. Generic `INVALID_CREDENTIALS` for unknown user, deactivated account or wrong password. `WRONG_APP` if a Floor Operator uses web or an office role uses mobile. Mobile response includes `token`. |
| `POST /api/auth/sign-out` | signed in | UC-28 | revokes the session on the server and clears the cookie |
| `GET /api/auth/me` | signed in | UC-07 | user, role, permissions, client |
| `POST /api/auth/change-password` | `account.self` | UC-29 | `{current_password, new_password, confirm_password}`; field errors in `details` |
| `GET /api/meta` | public | — | password minimum length, idle minutes, quality-values-confirmed flag |
| `GET /api/health` | public | — | database reachable |
| `GET /api/users/roles` | `user.manage` | UC-05 | five roles with permissions |
| `GET /api/users/stats` | `user.manage` | UC-05 | total / active / deactivated, active users by role |
| `GET /api/users?search=&role_id=&active=` | `user.manage` | UC-05 | list, search, filter |
| `GET /api/users/{id}` | `user.manage` | UC-05 | account details |
| `POST /api/users` | `user.manage` | UC-05 | `{name, username, password, role_id}`; `409 USERNAME_TAKEN` |
| `PUT /api/users/{id}/role` | `user.manage` | UC-05 2a | `{role_id}`; cannot remove own Administrator role |
| `POST /api/users/{id}/deactivate` | `user.manage` | UC-05 2b | cannot deactivate own account; no delete endpoint exists |
| `GET /api/rolls/stats` | `roll.view` | UC-12 | count per lifecycle status |
| `GET /api/rolls?search=&status=&limit=&offset=` | `roll.view` | UC-12 | search roll code, article, lot; filter by status |
| `POST /api/rolls` | `roll.register` | UC-12 | `{article_no, lot_no, length_m, width_cm}` → roll with generated `roll_code`, status `Registered`, Registration history (one transaction) |
| `GET /api/rolls/{roll_code}` | `roll.view` | UC-12 | roll, derived latest `result` (null if none), history |
| `GET /api/rolls/{roll_code}/qr.svg` | `roll.view` | UC-12 | QR (error correction M) encoding exactly the roll code |
| `GET /api/machines` | `machine.view` | UC-01 | machines, device state (`not_integrated`), active inspection |
| `GET /api/machines/{id}` | `machine.view` | UC-01 | one machine |
| `POST /api/inspections/check` | `roll.scan` | UC-01 1–4 | `{roll_code, machine_id}` → roll, `can_prepare`, `blockers[]`, `already_prepared` (nothing saved) |
| `POST /api/inspections` | `inspection.prepare` | UC-01 5–7 | creates `Ready` inspection; `409` with `MACHINE_BUSY`, `ROLL_ALREADY_PREPARED`, `ROLL_ALREADY_INSPECTED`, … |
| `GET /api/inspections/current?machine_id=` | `machine.view` | UC-01 | active inspection on the machine |
| `POST /api/inspections/{id}/cancel` | `inspection.cancel` | UC-02 1b | `Ready` → `Cancelled`; only the operator who prepared it |
| `GET /api/quality-rules/defect-types` | `rules.view` | UC-11 | reference list (not editable) |
| `GET /api/quality-rules/current` | `rules.view` | UC-11 | rules in use (latest version) |
| `GET /api/quality-rules/versions` | `rules.view` | UC-11 | all versions, newest first |
| `GET /api/quality-rules/versions/{n}` | `rules.view` | UC-11 | one version, read-only |
| `POST /api/quality-rules` | `rules.edit` | UC-11 | saves version `current+1`; `422 RULES_INVALID` with every problem; `409 RULES_CHANGED` if `base_version` is stale |
| `GET /api/dashboard/production` | `dashboard.view` | UC-08 | reports `available: false` until semester 8 |

## Permissions by role (ROLE_PERMISSION)

| Role | Permissions |
|---|---|
| Floor Operator | `account.self`, `roll.scan`, `inspection.prepare`, `inspection.cancel`, `machine.view` |
| Quality Inspector | `account.self`, `rules.view`, `rules.edit`, `dashboard.view` |
| Production Manager | `account.self`, `dashboard.view` |
| Inventory Manager | `account.self`, `roll.register`, `roll.view` |
| Administrator | `account.self`, `user.manage`, `machine.view` |

## Example: prepare an inspection (mobile)

```http
POST /api/inspections HTTP/1.1
Authorization: Bearer 3qk…
Content-Type: application/json

{ "roll_code": "TX-20261206-0003", "machine_id": 1 }
```

```json
{ "ok": true, "data": { "inspection_id": 7, "status": "Ready", "status_label": "Ready",
  "roll_code": "TX-20261206-0003", "roll_status": "Registered", "machine_name": "Inspection Machine 1",
  "operator_name": "Bilal Butt", "can_cancel": true, "can_start": false,
  "start_unavailable_reason": "Starting an inspection needs the camera and encoder integration planned for the next development phase." } }
```
