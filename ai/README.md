# TexEye AI — AI development groundwork (phase 1)

This folder prepares the data work for the defect detection model (UC-17, `DefectFinder`).
**Nothing here is connected to the operational applications.** No model is trained,
loaded or run by the back-end, web app or mobile app in phase 1 (brief section 13).

| Item | File |
|---|---|
| Expected dataset layout | `docs/dataset_layout.md` |
| Defect class documentation (provisional) | `docs/defect_classes.md` |
| Annotation guidelines | `docs/annotation_guidelines.md` |
| Dataset limitations log | `docs/dataset_limitations.md` |
| Dataset exploration report | `scripts/explore_dataset.py` |
| Train / validation / test split | `scripts/split_dataset.py` |

## Quick start

```bash
cd ai
python3 -m venv .venv && . .venv/bin/activate
pip install pillow
# put images under data/raw/<class_name>/... (see docs/dataset_layout.md)
python scripts/explore_dataset.py data/raw --out reports/exploration.md
python scripts/split_dataset.py data/raw --out data/splits --seed 42 --val 0.15 --test 0.15
```

Both scripts use only Python and Pillow, are deterministic (fixed seed), and never modify
the raw images. The split is grouped by **source roll** when file names follow
`<rollcode>_<n>.jpg`, so frames of the same roll never appear in two splits.

## Rules carried from the SRDS
* The model file is replaceable behind `DefectFinder` (SRDS 4.3.5); keep its version in `modelVersion`.
* Defect classes must match the `DEFECT_TYPE` reference table. The current list is a
  demonstration list and is **To Be Confirmed** with the mill.
* Images from the mill's floor (dust, lint, variable light) must be part of validation and test.
