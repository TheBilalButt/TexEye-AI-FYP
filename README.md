# TexEye AI — Phase 1 (7th semester)

AI-Based Fabric Defect Detection and Quality Management System — the working foundation:
one shared back-end and database, a web application for the four office roles, and an
Android app for the Floor Operator.

| Part | Technology | Folder |
|---|---|---|
| Back-end and REST API | Python 3.12, FastAPI, SQLAlchemy 2, Alembic | `backend/` |
| Database | PostgreSQL 16 | migrations in `backend/alembic/` |
| Web application | React 18, TypeScript, Vite | `web/` |
| Android app | React Native (Expo SDK 52), TypeScript, expo-camera | `mobile/` |
| Shared design tokens, status labels, API client | TypeScript | `shared/` |
| AI groundwork (not connected to the apps) | Python | `ai/` |
| Documentation | Markdown | `docs/` |

## Phase 1 scope

| Use case | Status |
|---|---|
| UC-07 Sign In · UC-28 Sign Out · UC-29 Change Password | Complete (web + mobile) |
| UC-05 Manage Users and Roles | Complete (web, Administrator) |
| UC-12 Register Fabric Roll + printable QR label | Complete (web, Inventory Manager) |
| UC-01 Scan Roll QR Code + Inspection.prepare() | Complete (mobile, Floor Operator) |
| UC-11 Configure Quality Rules with versioning | Complete (web, Quality Inspector) |
| UC-02 Start Inspection | Partial: only **Cancel prepared inspection**; Start is shown as unavailable |
| UC-08 View Dashboard and Reports | Partial: dashboard structure with honest empty states |

Everything else (hardware, AI inference, grading, fabric map, reports, statistics, notifications,
storage and scrap) is listed in [`docs/SEMESTER_8_BACKLOG.md`](docs/SEMESTER_8_BACKLOG.md).

## Quick start (development)

Full instructions: [`docs/SETUP.md`](docs/SETUP.md).

```bash
# 1. Database (PostgreSQL 16)
createdb texeye && createuser texeye -P

# 2. Back-end
cd backend
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # set TEXEYE_DATABASE_URL and TEXEYE_SEED_ADMIN_PASSWORD
alembic upgrade head
python -m seed.seed             # roles, first Administrator, machines, demo quality rules v1
uvicorn app.main:app --host 0.0.0.0 --port 8000
# API docs: http://localhost:8000/docs

# 3. Web app (new terminal, repository root)
npm install
npm run web                     # http://localhost:5173

# 4. Android app
cd mobile && npx expo run:android      # or build an APK: see docs/SETUP.md
```

## Demonstration workflow (brief section 15)

1. Administrator signs in on the web → **User Management → Add user** → Floor Operator.
2. Administrator creates an Inventory Manager and a Quality Inspector the same way.
3. Inventory Manager signs in → **Register Roll** → the roll is saved as *Registered* with a
   Registration history entry → **Print label**.
4. Floor Operator signs in on the phone → chooses the machine → **Scan Roll QR Code** on the printed label.
5. The app shows the roll from the shared back-end → **Confirm roll** → inspection *Ready*.
6. **Cancel Inspection** → inspection *Cancelled*, roll still *Registered*, machine free.
7. Quality Inspector signs in → **Quality Rules** → edit → **Save as version N+1**; version N stays unchanged.

## Documentation

| Document | Content |
|---|---|
| [`docs/SETUP.md`](docs/SETUP.md) | Installation, configuration, running all parts, building the APK |
| [`docs/API.md`](docs/API.md) | Endpoints, permissions, request and error formats |
| [`docs/TESTING.md`](docs/TESTING.md) | Test plan and the record of which tests were executed |
| [`docs/SCOPE_CHECKLIST.md`](docs/SCOPE_CHECKLIST.md) | Development-scope checklist against the brief |
| [`docs/TRACEABILITY.md`](docs/TRACEABILITY.md) | Use case and functional requirement → code → tests |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Document conflicts found and how each was resolved |
| [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) | Graphite + Copper tokens and UI rules |
| [`docs/SEMESTER_8_BACKLOG.md`](docs/SEMESTER_8_BACKLOG.md) | Remaining functionality |
