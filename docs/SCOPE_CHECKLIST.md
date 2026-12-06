# Development-scope checklist (brief sections 3–17)

Legend: ✅ implemented · 🟡 partial by design · ⏭ semester 8 · 🧪 implemented, needs the team's test run (see TESTING.md)

## Use cases (brief §3)

| Use case | Required | Status |
|---|---|---|
| UC-01 Scan Roll QR Code | Complete | ✅ 🧪 real camera scan to be verified on a phone |
| UC-05 Manage Users and Roles | Complete | ✅ |
| UC-07 Sign In | Complete | ✅ |
| UC-11 Configure Quality Rules | Complete | ✅ |
| UC-12 Register Fabric Roll | Complete | ✅ |
| UC-28 Sign Out | Complete | ✅ |
| UC-29 Change Password | Complete | ✅ |
| UC-02 Cancel Prepared Inspection | Partial | 🟡 cancel only; Start visibly unavailable |
| UC-08 Dashboard and Reports | Partial | 🟡 structure + empty states, no invented data |

## Access control (§5)
- ✅ Five roles, one role per user; permissions in ROLE_PERMISSION, checked on the server for every endpoint
- ✅ Username/password, show/hide, required-field validation, generic invalid-credentials message, deactivated rejection
- ✅ Server-side sessions (digest stored), idle and absolute expiry, HttpOnly SameSite=Strict cookie + CSRF header on web, SecureStore bearer token on mobile
- ✅ Redirect to role home; Floor Operator mobile-only, office roles web-only
- ✅ Loading and network-error states on both clients
- ✅ Sign out revokes the session server-side and removes credentials from the client
- ✅ Change password: current check, confirmation, salted hash, success/error messages
- ✅ No public sign-up, no self-assigned roles, no social login

## Web (§6)
- ✅ Administrator dashboard (total, active, deactivated, active by role — from records); user list, search, filters, create, assign/change role, deactivate, details; duplicate rejection; no delete; hardware shown as next phase
- ✅ Inventory dashboard (counts by status from records), inventory table, search (code/article/lot), status filter, pagination, roll details, history, derived quality result ("None yet")
- ✅ Registration form with exactly article, lot, length (m), width (cm); validation; unique code; Registered status; Registration history; one transaction
- ✅ Working QR generation (server, encodes roll code), label preview, print page (100 × 60 mm), identical reprints 🧪 scan compatibility to verify on a phone
- ✅ Quality Inspector dashboard + Quality Rules: point rules by type and size, severity, points, grade limits, minimum confidence, borderline range, alert severity, maximum defect rate (per 100 m), length margin; overlap/order/range validation with clear messages; every save = new version; old versions read-only and never changed; demonstration values clearly labelled
- 🟡 Production Manager dashboard, daily statistics, reports, notifications: layout per sketch, empty states, unit "defects per 100 m"

## Mobile (§7)
- ✅ Branding, sign-in, password toggle, validation, Floor Operator only
- ✅ Operator dashboard: name and role, machine, current inspection state, Scan action, account, change password, sign out
- ✅ Devices shown as "Not connected" (never as connected)
- ✅ Camera QR scanning (expo-camera), permission request/denial handling, manual entry fallback, invalid/unregistered/ineligible/busy/repeated scans, network failure
- ✅ Roll details (code, article, lot, length, width, lifecycle status, latest result, machine)
- ✅ Eligibility and machine checks on the back-end (`canInspect`, `hasActiveInspection`)
- ✅ Prepare: Ready inspection linked to roll, machine, operator; roll status unchanged; duplicates prevented (lock + partial unique indexes); earlier inspections kept
- ✅ Cancel Ready inspection: Cancelled, record kept, roll unchanged, machine released
- ✅ No inspection history, settings or other unauthorized operator functions
- 🧪 APK build and on-device test by the team

## Back-end and database (§8)
- ✅ Tables per data dictionary for the phase-1 entities (+ RESULT, + technical AUTH_SESSION); FKs, unique and CHECK constraints
- ✅ Alembic migration; seed: roles, Administrator (password from environment), machines, demo defect types and rules v1; no fake inspections or results
- ✅ Salted hashing, sessions, backend RBAC, input validation, unique username/roll code, transactions, consistent envelope, error handling, quality versioning, environment configuration, no secrets in code

## Status values (§9) — ✅ exact internal values, readable labels in UI, lifecycle separate from result

## Design system (§10–11)
- ✅ Graphite + Copper tokens centralised in `shared/src/tokens.ts`; dark default, light alternative; functional status colours separate from copper; text + icon on every status
- ✅ Inter font, Lucide icons, 8–12 px radius, 8-point spacing, minimal shadows, restrained copper, subtle woven-grid brand mark
- ✅ Loading, empty, success, error, validation, confirmation dialogs, cancel/back, disabled states, responsive layouts, keyboard navigation, visible focus, network errors

## AI groundwork (§13) — ✅ dataset layout, exploration and split scripts, provisional class list, annotation guidelines, limitations log; nothing connected to the apps

## Deliverables (§17)
| # | Deliverable | Location |
|---|---|---|
| 1 | Web source | `web/` |
| 2 | Mobile source | `mobile/` |
| 3 | Back-end source | `backend/app/` |
| 4 | Schema and migrations | `backend/alembic/versions/0001_phase1_initial.py`, models in `backend/app/*/models.py` |
| 5 | Seed data | `backend/seed/seed.py` |
| 6 | API documentation | `docs/API.md` + live `/docs` |
| 7 | UI components and theme tokens | `shared/src/tokens.ts`, `web/src/components/`, `mobile/src/components/` |
| 8 | Environment example | `backend/.env.example` |
| 9–10 | Installation and run instructions | `README.md`, `docs/SETUP.md` |
| 11 | Testing documentation and results | `docs/TESTING.md`, `docs/test-results/` |
| 12 | This checklist | `docs/SCOPE_CHECKLIST.md` |
| 13 | Traceability | `docs/TRACEABILITY.md` |
| 14 | Remaining functionality | `docs/SEMESTER_8_BACKLOG.md` |
