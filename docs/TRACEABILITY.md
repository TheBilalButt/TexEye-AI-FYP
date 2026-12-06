# Use case and functional requirement traceability (phase 1)

| Use case | FR / NFR | Back-end (class operation → code) | Web / mobile | Tests |
|---|---|---|---|---|
| UC-07 Sign In | FR-ACC-01, FR-ACC-03, FR-ACC-04, NFR-SEC-01 | `Database.findUser` → `access_control/service.find_user`; `User.signIn` → `service.sign_in` + `passwords.verify_password`; `Role.canDo` → `Role.can_do`, `deps.require` | web `pages/SignIn.tsx`, `App.tsx` guards; mobile `SignInScreen.tsx` | unit: access control; int: sign-in tests |
| UC-28 Sign Out | FR-ACC-05, NFR-SEC-04 | `User.signOut` → `service.sign_out`; idle/absolute expiry → `deps.get_current` | web user menu; mobile `AccountScreen.tsx` (token deleted from SecureStore) | unit: session states; int: sign-out tests |
| UC-29 Change Password | FR-ACC-06, FR-ACC-02 | `User.signIn(current)` + `User.changePassword` → `service.change_password` | web `account/ChangePassword.tsx`; mobile `ChangePasswordScreen.tsx` | unit: password rules; int: `test_change_password` |
| UC-05 Manage Users and Roles | FR-ACC-02, FR-ACC-07, FR-ACC-08 | `User.create`, `User.setRole`, `User.deactivate`, `Database.getUsers` → `service.create_user / set_role / deactivate / list_users` | web `admin/AdminDashboard.tsx`, `admin/Users.tsx` | int: create, duplicate, role change, self-deactivation, no delete, filters, stats |
| UC-12 Register Fabric Roll | FR-ROL-01, FR-ROL-02, FR-ROL-03, FR-ROL-07 | `FabricRoll` + `RollHistory(Registration)` in one transaction → `roll_inventory/service.register_roll`; `FabricRoll.getQrCode` → `service.qr_svg` | web `inventory/*` (register, list, detail, print label) | unit: code format, validation; int: registration, uniqueness, QR, search |
| UC-01 Scan Roll QR Code | FR-INS-01, FR-INS-02, FR-INS-03 | `Database.findRoll`; `FabricRoll.canInspect` → `roll_inventory/domain.can_inspect`; `Machine.hasActiveInspection` → `machine_hardware/service.active_inspection`; `Inspection.prepare` → `inspection_records/service.prepare` | mobile `HomeScreen.tsx`, `ScanScreen.tsx` (expo-camera), `RollDetailsScreen.tsx` | unit: canInspect, blockers; int: scan/prepare/busy/ineligible/re-inspection |
| UC-02 (partial) | FR-INS-06 | `Inspection.cancel` → `inspection_records/service.cancel` | mobile `PreparedCard` (Start disabled with reason) | unit: can_cancel; int: cancel, owner-only |
| UC-11 Configure Quality Rules | FR-CFG-05, FR-CFG-06, FR-CFG-07 | `QualityRules.check` → `quality_grading/domain.QualityRulesDraft.check`; `Database.getRules(version)` → `service.get_rules`; new version → `service.save_new_version` | web `quality/QualityRules.tsx`, `QualityDashboard.tsx` | unit: 13 rule checks; int: versioning, invalid, stale |
| UC-08 (partial) | FR-RPT-06 (structure only) | `reporting/router.production` returns `available: false` | web `production/ProductionDashboard.tsx` | int: `test_production_dashboard_reports_not_available` |

## SRDS package → code folder

| SRDS package (Table 5.1) | Folder |
|---|---|
| Access Control | `backend/app/access_control` |
| Roll and Inventory | `backend/app/roll_inventory` |
| Machine and Hardware | `backend/app/machine_hardware` |
| Inspection Records | `backend/app/inspection_records` |
| Quality and Grading | `backend/app/quality_grading` |
| Reporting | `backend/app/reporting` |
| Data Access | `backend/app/data_access` |
| Common Types | `backend/app/common_types`, `shared/src/statuses.ts` |
| Presentation (WebApp, MobileApp) | `web/`, `mobile/` |
| Edge Inspection | not built in phase 1 (semester 8) |

## Status values (SRDS Table 5.6)

Stored exactly as `Registered, InInspection, Inspected, Stored, Disposed` / `Ready, Running, Ended, Cancelled` /
`Accepted, Rejected, NeedsReview, Incomplete` / `Minor, Major, Critical`, enforced by database CHECK
constraints and Python enums. Readable labels ("In Inspection", "Needs Review") exist only in the UI.
The roll lifecycle status and the quality result are separate; the result is derived, never stored on the roll.
