# Dataset layout

```
ai/data/
  raw/                      # never edited; one folder per class
    no_defect/
    hole/
    stain/
    broken_end/
    missing_pick/
    slub/
    oil_spot/
  annotations/              # bounding boxes (YOLO txt or COCO json), same file stems as images
  splits/                   # written by scripts/split_dataset.py
    train.txt  val.txt  test.txt  split_summary.json
reports/                    # written by scripts/explore_dataset.py
```

* File name convention: `<rollcode or source id>_<frame number>.<ext>`, e.g. `TX-20261206-0003_00017.jpg`.
  The part before the last underscore is the **group** used to keep one roll in one split.
* Class folder names are lower-case snake_case versions of the `DEFECT_TYPE` names.
* Do not put personal data (faces, names) in images.
