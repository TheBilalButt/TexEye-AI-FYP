# Document conflicts and implementation decisions

The SRDS, the finalized diagrams and the phase 1 brief are the source of truth. Where they
disagree or leave something open, the decision below was made **before** implementing the
affected function. None of them changes the SRDS or the diagrams.

| # | Topic | What the documents say | Decision (approved / default) |
|---|---|---|---|
| D-01 | Technology stack | SRDS 3.3.3: chosen during implementation | FastAPI + PostgreSQL, React + Vite, Expo (React Native) — **approved by the team** |
| D-02 | Session storage | ERD has no session table; UC-28 requires that sign-out really ends access | Technical `auth_session` table (token digest only), documented as infrastructure, not a domain entity — **approved** |
| D-03 | Defect types in UC-11 | Brief lists "defect types" under quality rules; SRDS treats `DefectType` as reference data known to the AI model, and UC-11 edits point rules per type | Defect types are a seeded reference list, selectable but not editable in UC-11 — **approved** |
| D-04 | Machine selection | UC-01 needs "the machine" but no use case says how it is chosen | Operator chooses the machine once on the phone; it is remembered on the device |
| D-05 | Sketch items outside the SRDS | Mobile sketch shows *Inspection History* and *Settings* | Not implemented (no use case gives them to operators); tabs are Home / Scan / Account |
| D-06 | Deactivated account message | Brief: generic message *and* deactivated rejection; UC-07 2a refuses before checking the password | Same generic message for unknown user, deactivated account and wrong password (FR-ACC-03), so usernames are not revealed |
| D-07 | Width validation | UC-12 2a requires only a positive length | Width must also be positive (brief §6.2); no other mandatory field added |
| D-08 | Roll code format | Not specified | `TX-YYYYMMDD-NNNN`, unique constraint plus retry on collision |
| D-09 | QR content | UC-12: QR label is a team decision | The QR encodes exactly the roll code (error correction M), generated on the server by `FabricRoll.getQrCode()`; reprints are identical |
| D-10 | Idle time-out, password rules, quality values | SRDS: To Be Confirmed | Configurable (`TEXEYE_SESSION_IDLE_MINUTES`=30, `TEXEYE_PASSWORD_MIN_LENGTH`=8); quality values labelled *Demonstration values* until `TEXEYE_QUALITY_VALUES_CONFIRMED=true` |
| D-11 | "Latest result" of a roll | ERD: derived from the RESULT of the latest inspection | Latest inspection **that has a RESULT**; Ready/Cancelled inspections have no result and do not hide an earlier Incomplete result (otherwise a cancelled re-inspection would block the roll) |
| D-12 | Duplicate active inspections | UC-01 checks only the machine | Also one Ready/Running inspection per roll (one physical roll cannot be on two machines); both enforced by partial unique indexes |
| D-13 | Repeated scan | Not specified | Scanning a roll already prepared on the same machine shows that inspection instead of an error |
| D-14 | Who may cancel | UC-02 1b: the operator | Only the operator who prepared the inspection |
| D-15 | Role change and password change | Not specified | Role change signs the user out everywhere; password change signs out the user's other devices |
| D-16 | Own account | UC-05 2c: cannot deactivate own account | Also cannot remove own Administrator role (prevents locking the system) |
| D-17 | Grade order | UC-11: "grade limits out of order" | Grades are listed best → worst; each limit must be strictly higher than the previous |
| D-18 | Size ranges | UC-11: "overlapping size ranges" | Ranges are [min, max) per defect type; touching ranges (7.5–15 after 0–7.5) are valid |
| D-19 | Hardware state | Brief: never show devices as connected | Camera and encoder are reported as "Not connected" (`not_integrated`) and Start is disabled with the reason |
| D-20 | Tables created in phase 1 | Brief: listed entities only "where required" | ROLE, ROLE_PERMISSION, USER, FABRIC_ROLL, ROLL_HISTORY, MACHINE, INSPECTION, QUALITY_RULES, POINT_RULE, GRADE_LIMIT, DEFECT_TYPE, plus RESULT (needed by `canInspect()`), plus technical AUTH_SESSION. Other ERD tables come with their features in semester 8; `FABRIC_ROLL.area_id` is added with STORAGE_AREA |
| D-21 | Password hashing | NFR-SEC-02: standard algorithm | scrypt (Python standard library, random 16-byte salt, parameters stored with the hash) |
