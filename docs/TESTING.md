# Testing documentation and results

## 1. Honest execution record

The code was written in a build workspace **without network access**. Python packages
(FastAPI, SQLAlchemy, psycopg, segno), a PostgreSQL server, the npm packages and the
Android SDK could not be installed there. The table records exactly what was executed.

| # | Check | Where | Executed? | Result |
|---|---|---|---|---|
| R1 | Back-end unit tests `pytest tests/unit` (51 tests) | build workspace, Python 3.13 + pydantic 2.13 | **Yes** | **51 passed**, 0 failed (`docs/test-results/pytest_2026-12-06_workspace.txt`) |
| R2 | Back-end integration tests `pytest tests/integration` (28 tests) | needs FastAPI, SQLAlchemy, httpx, segno | **No** — skipped (packages unavailable) | Must be run by the team: see §3 |
| R3 | Python syntax check of all back-end, seed, migration and test files (`python -m compileall`) | build workspace | **Yes** | passed |
| R4 | TypeScript strict type-check of `web/` + `shared/` (with type stubs for React, React Router and Lucide, which were not installable) | build workspace, TypeScript 7.0 | **Yes** | 0 errors in project code |
| R5 | TypeScript strict type-check of `mobile/` + `shared/` (stubs for React Native, Expo, React Navigation) | build workspace | **Yes** | 0 errors in project code; library types not verified |
| R6 | Visual review of the web screens in dark and light mode, desktop 1440 px and phone 390 px (rendered in Chromium with mocked API responses) | build workspace | **Yes** | layout, contrast, empty states and labels reviewed; issues found were fixed |
| R7 | AI scripts on a synthetic 60-image dataset (exploration report, grouped split, no leakage between splits) | build workspace | **Yes** | passed |
| R8 | Real QR print → phone scan → prepare → cancel | needs the server, a printer and an Android phone | **No** | Must be run by the team: see §4 (test M-09 to M-14) |
| R9 | Android build (`expo run:android` / EAS APK) | needs Android SDK or Expo account | **No** | Must be run by the team |

### Executed on the team laptop (Windows 11, 2026-12-07)

| # | Check | Result |
|---|---|---|
| L1 | `pytest tests/unit tests/integration` on SQLite (Python 3.11.9, FastAPI 0.165, SQLAlchemy 2.0.59, psycopg 3.3.9) | **79 passed** (`test-results/pytest_2026-12-07_sqlite_local.txt`) |
| L2 | Same suite with integration tests on **PostgreSQL 16.16** (`texeye_test`) | **79 passed** (`test-results/pytest_2026-12-07_postgresql_local.txt`). First run: 2 failed (`FOR UPDATE cannot be applied to the nullable side of an outer join`), fixed in `inspection_records/service.py` and `machine_hardware/service.py`, then all passed |
| L3 | `npm run typecheck` (web + mobile) with the real library types | 0 errors |
| L4 | `npm run build -w web` | built |
| L5 | `expo-doctor` (mobile) | 18/18 checks after aligning `react-native` to 0.76.9 and using Expo's default monorepo Metro config |
| L6 | Manual web run against the live back-end and PostgreSQL: M-01, M-02, M-03, M-04, M-07, M-08, M-09 (on screen), M-17 (confidence 1.2), M-18, M-19, M-21, M-24; light/dark toggle on User Management (M-22 only partly); role guard (Inventory Manager opening User Management → "Access restricted"); sign out then protected URL → sign-in | all as expected. Found and fixed: roll code used the UTC date (rolls registered after midnight local time got the previous day), and the on-screen QR label wrapped the roll code |
| L7 | The phone's API calls (bearer token) against the server's **Wi-Fi address**: sign-in as Floor Operator, machines with devices "Not connected", scan check with a lower-case code, foreign QR (422), unregistered code (404), prepare → Ready (201), second roll on the busy machine (409), cancel → Cancelled, machine free, token rejected after sign-out (401) | all as expected |
| L8 | `Start_TexEye_AI` / `Stop_TexEye_AI`: full stop, start, then the signed-in session, users, rolls and rule versions still present | passed |

Not executed: M-05, M-06, M-23, and everything that needs the physical phone and camera
(M-10 to M-16, M-20 on the phone).

Nothing in R2, R8 or R9 is claimed as passed. Record your own results in the empty columns of §4
and keep the pytest output under `docs/test-results/`.

## 2. Automated tests

### Unit tests — `backend/tests/unit` (executed: 51 passed)

| File | What it proves |
|---|---|
| `test_access_control.py` | salted hashes differ per password and verify; wrong/corrupt hashes rejected; password rules; every role has `account.self`; permissions separated per role; only Floor Operator uses mobile; token digest; session states active / idle / expired / revoked |
| `test_rolls_and_inspections.py` | roll code format and uniqueness; scanned code normalisation and rejection; registration validation (required, positive, 2 decimals, no extra fields); `canInspect()` for every status/result combination; prepare blockers (machine busy, roll prepared elsewhere, several reasons); only Ready can be cancelled; status labels keep internal values |
| `test_quality_rules.py` | `QualityRules.check()`: valid rules pass; touching ranges allowed; overlaps rejected (same type only); empty or reversed ranges; grade order and equal limits; duplicate grades; confidence bounds 0–1 inclusive; other values; missing lists; unknown type, negative points, bad severity; all errors reported at once |

### Integration tests — `backend/tests/integration/test_api_flows.py` (28 tests, to be executed)

Run the real FastAPI app against a fresh database (SQLite temporary file by default, or
PostgreSQL with `TEXEYE_TEST_DATABASE_URL`). They cover the brief's acceptance list:

| Acceptance item (brief §16) | Test |
|---|---|
| Valid and invalid login, generic message | `test_valid_and_invalid_sign_in`, `test_required_fields` |
| Role-to-app rule | `test_operator_only_on_mobile_office_only_on_web` |
| Deactivated account rejection | `test_deactivated_account_rejected_and_sessions_ended` |
| Secure Sign Out | `test_sign_out_blocks_further_access`, `test_web_sign_out_clears_cookie`, `test_cookie_write_without_csrf_header_rejected` |
| Change Password validation | `test_change_password` |
| Duplicate username rejection | `test_create_user_and_duplicate_username` |
| Role change, statistics from records | `test_change_role_and_stats`, `test_filter_users` |
| Users never deleted; no self-deactivation | `test_users_never_deleted`, `test_admin_cannot_deactivate_self` |
| Unauthorized role access rejection | `test_unauthorised_roles_rejected` |
| Valid and invalid roll registration (one transaction) | `test_register_roll_creates_history_in_one_transaction`, `test_invalid_registration_saves_nothing` |
| Unique roll code generation | `test_roll_codes_unique` |
| QR label encodes roll code; reprint identical | `test_qr_label_encodes_roll_code` |
| Inventory search and filter | `test_inventory_search_and_filter` |
| Correct Ready inspection; repeated scan; duplicate prevention; cancellation; roll status kept | `test_scan_prepare_cancel_flow` |
| Unregistered / invalid code | `test_unregistered_and_invalid_codes` |
| Machine busy; roll prepared on another machine | `test_machine_busy_and_roll_elsewhere` |
| Only the preparing operator can cancel | `test_only_owner_can_cancel` |
| Ineligible roll; Incomplete re-inspection; earlier inspection kept | `test_ineligible_roll_and_incomplete_reinspection` |
| Quality rules versioning; previous version preserved | `test_quality_rules_versioning` |
| Invalid quality rules rejected and not saved | `test_invalid_rules_rejected_and_not_saved` |
| Concurrent edit protection | `test_stale_version_rejected` |
| UC-08 does not claim data | `test_production_dashboard_reports_not_available` |

**Race conditions:** the partial unique indexes `uq_inspection_active_machine` and
`uq_inspection_active_roll` make a second active inspection impossible at database level, and
`SELECT … FOR UPDATE` on the machine row serialises preparation on PostgreSQL. Run the
integration tests against PostgreSQL once to confirm this on the real database.

## 3. How to run the automated tests

```bash
cd backend && . .venv/bin/activate
pytest -v tests/unit
pytest -v tests/integration
TEXEYE_TEST_DATABASE_URL=postgresql+psycopg://texeye:<pw>@localhost:5432/texeye_test pytest -v tests/integration
pytest -v > ../docs/test-results/pytest_$(date +%F)_team.txt     # keep the record
cd .. && npm run typecheck                                        # real library types this time
```

## 4. Manual end-to-end tests (to execute and record)

| ID | Steps | Expected | Result | Date / tester |
|---|---|---|---|---|
| M-01 | Web: sign in with an empty form | "Enter your username / password" under the fields | | |
| M-02 | Web: wrong password, then unknown username | Same generic message both times | | |
| M-03 | Web: sign in as Floor Operator | "Floor Operators sign in with the TexEye AI mobile app." | | |
| M-04 | Admin: add user with an existing username | Error on Username; nothing saved | | |
| M-05 | Admin: change a user's role; that user refreshes | User is signed out; next sign-in opens the new role's home | | |
| M-06 | Admin: deactivate a signed-in user | That user's next action returns to sign-in | | |
| M-07 | Inventory: register with length 0 / width −1 / empty lot | Field errors; no roll in the list | | |
| M-08 | Inventory: register a valid roll | Code `TX-YYYYMMDD-NNNN`, status Registered, history "Registration", no quality result | | |
| M-09 | Print the label (100 × 60 mm or A4) | QR and code printed black on white | | |
| M-10 | Phone: sign in as Floor Operator, choose machine | Camera and Encoder show "Not connected" | | |
| M-11 | Phone: deny camera permission | Explanation, "Open settings" and manual code entry | | |
| M-12 | Phone: scan the printed label | Roll details match the web record | | |
| M-13 | Phone: Confirm roll | "Inspection ready"; Start disabled with reason; web roll still Registered | | |
| M-14 | Phone: Cancel Inspection | Cancelled; roll Registered; machine free; scanning again works | | |
| M-15 | Second phone: prepare another roll on the same machine | "…already has a ready inspection" | | |
| M-16 | Phone: scan a random QR code / turn Wi-Fi off and scan | "Not a TexEye AI label" / "Cannot reach the TexEye AI server" | | |
| M-17 | Quality Inspector: overlapping ranges, grades out of order, confidence 1.2 | All three errors shown; no new version | | |
| M-18 | Quality Inspector: valid change → Save as version N+1 | Version N+1 in use; version N opens read-only unchanged | | |
| M-19 | Change password on web and phone (wrong current, mismatch, success) | Field errors; success message; old password rejected | | |
| M-20 | Sign out on phone; press Back | Sign-in screen; no data visible | | |
| M-21 | Restart the back-end; sign in again | All users, rolls, inspections and rule versions still present | | |
| M-22 | Toggle dark/light mode on every web screen and the phone | Text readable; statuses show text + icon | | |
| M-23 | Web at 1440 px, 1024 px and phone width; keyboard only (Tab, Enter, Esc) | Usable layout; visible focus ring; dialogs trap focus and close with Esc | | |
| M-24 | Production Manager dashboard | Empty states only; defect rate unit "defects per 100 m"; no invented numbers | | |
