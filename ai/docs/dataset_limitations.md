# Dataset limitations log

Record every known limitation here before training. Initial entries:

| Date | Limitation | Effect | Action |
|---|---|---|---|
| 2026-12 | No images from the mill's own camera yet (camera model To Be Confirmed). | Public or phone images differ in resolution, lighting and scale from the line camera. | Re-collect on site once the camera is installed; keep public data for pre-training only. |
| 2026-12 | Defect class list is provisional. | Class mapping may change. | Keep raw images by source; relabel after the mill confirms classes. |
| 2026-12 | Class imbalance expected (few holes, many clean images). | Accuracy alone is misleading. | Report per-class precision/recall; use the exploration report counts. |
