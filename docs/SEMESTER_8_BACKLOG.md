# Remaining functionality for semester 8

Grouped by SRDS module. Each item names the use case and where it plugs into the phase 1 code.

## 1. Hardware and Inspection Monitoring
| Use case | Work | Plugs into |
|---|---|---|
| UC-06 Configure and Calibrate Hardware | CAMERA, ROTARY_ENCODER, CALIBRATION_RECORD tables; set-up screen (Administrator); `Camera.calibrate`, `RotaryEncoder.calibrate`, `Machine.recordCalibration` | `machine_hardware/`; replace `DEVICE_NOT_INTEGRATED` with real state |
| UC-15 Capture Fabric Images | Edge Inspection Service on the edge PC; `Camera.captureFrame` | new `edge/` service, REST to back-end |
| UC-16 Read Encoder Pulses | `RotaryEncoder.addPulses / getPositionM / getSpeed` | edge service |
| UC-02 Start Inspection | `Machine.checkDevices`, `Inspection.start`, roll → InInspection (history StatusChange); enable Start on mobile | `inspection_records/service`, `PreparedCard` |
| UC-04 Stop Inspection | `Inspection.stop(reason)`, `closeOpenUncheckedAreas` | `inspection_records/` |
| UC-19 Monitor Inspection Reliability | `StatusChecker` | edge service |
| UC-20 Mark Uninspected Section | UNCHECKED_AREA | `inspection_records/` |
| UC-21 Generate Alert · UC-03 Respond to Alert | ALERT, buzzer and warning light, push to mobile | edge + back-end + mobile |

## 2. AI Detection and Location
| UC-17 Detect and Classify Defects | `DefectFinder.predict` with a validated model file | edge service; uses `ai/` dataset work |
| UC-18 Locate and Track Defects | `DefectFinder.track`, DEFECT table (ai_type_id + type_id) | edge + `inspection_records/` |

## 3. Quality and Grading, Digital Fabric Map
| UC-22 Grade Roll | `Grader.gradeRoll`, `QualityRules.getSeverity/getPoints/getGrade/isBorderline`, RESULT rows with `rules_id` | `quality_grading/` (rules versioning already in place) |
| UC-23 Flag Roll for Review | `Grader.needsReview`, `Result.sendForReview` | `quality_grading/`; web "Flagged Rolls" |
| UC-09 Review Flagged Roll · UC-10 Correct Defect Label | REVIEW, LABEL_CHANGE, Digital Fabric Map (`Inspection.drawFabricMap`) | web "Quality Review" |

## 4. Smart Operations (inventory)
| UC-24 Update Roll and Inventory Records | automatic status/result history after grading | `roll_inventory/` |
| UC-13 Confirm Roll Storage Location | STORAGE_AREA, `FABRIC_ROLL.area_id` (new migration), `FabricRoll.store` | `roll_inventory/` |
| UC-14 Approve Scrap Disposal | SCRAP_REQUEST, `ScrapRequest.approve` | `roll_inventory/` |

## 5. Reporting
| UC-25 Generate Inspection Report | REPORT (versioned PDFs), file store | `reporting/` |
| UC-26 Update Production Statistics | DAILY_TOTALS, `INSPECTION.is_counted` | `reporting/`; fill the Production dashboard cards |
| UC-27 Notify High Defect Rate | NOTIFICATION, `DailyTotals.isTooHigh / notifyManagers` | `reporting/`; web Notifications |
| UC-08 (complete) | period selection, totals, defects by type, report download | `ProductionDashboard.tsx` |

## 6. Production readiness
* HTTPS for web and API (NFR-SEC-03); remove `usesCleartextTraffic` from the Android build.
* Database and file-store backups (NFR-SEC-06, interval To Be Confirmed).
* Confirm with the mill: idle time-out, password rules, defect classes and all quality rule values,
  then set `TEXEYE_QUALITY_VALUES_CONFIRMED=true`.
* Offline buffering on the edge PC (SRDS 3.3.4).
