"""Deterministic train / validation / test split, stratified by class and grouped by source roll.

Usage:  python scripts/split_dataset.py data/raw --out data/splits --seed 42 --val 0.15 --test 0.15
Writes train.txt, val.txt, test.txt (relative paths) and split_summary.json. Raw images are not copied or changed.
Files named <group>_<n>.<ext> keep every image of one group (e.g. one roll) in the same split.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def group_of(p: Path) -> str:
    stem = p.stem
    return stem.rsplit("_", 1)[0] if "_" in stem else stem


def split(root: Path, seed: int, val: float, test: float) -> dict[str, list[str]]:
    if not (0 <= val < 1 and 0 <= test < 1 and val + test < 1):
        raise ValueError("val and test must be fractions with val + test < 1")
    by_class: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in EXTS and len(p.relative_to(root).parts) > 1:
            cls = p.relative_to(root).parts[0]
            by_class[cls][group_of(p)].append(str(p.relative_to(root)))
    out = {"train": [], "val": [], "test": []}
    rng = random.Random(seed)
    for cls in sorted(by_class):
        groups = sorted(by_class[cls])
        rng.shuffle(groups)
        n = len(groups)
        n_test = round(n * test)
        n_val = round(n * val)
        if n >= 3:                                   # keep at least one group per split when possible
            n_test, n_val = max(n_test, 1 if test > 0 else 0), max(n_val, 1 if val > 0 else 0)
        for i, g in enumerate(groups):
            part = "test" if i < n_test else "val" if i < n_test + n_val else "train"
            out[part].extend(sorted(by_class[cls][g]))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", type=Path, default=Path("data/splits"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--val", type=float, default=0.15)
    ap.add_argument("--test", type=float, default=0.15)
    a = ap.parse_args(argv)
    parts = split(a.root, a.seed, a.val, a.test)
    a.out.mkdir(parents=True, exist_ok=True)
    for name, files in parts.items():
        (a.out / f"{name}.txt").write_text("\n".join(files) + ("\n" if files else ""), encoding="utf-8")
    summary = {name: {"images": len(files),
                      "per_class": {c: sum(1 for f in files if f.split('/', 1)[0] == c)
                                    for c in sorted({f.split('/', 1)[0] for f in files})}}
               for name, files in parts.items()}
    summary["seed"] = a.seed
    (a.out / "split_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
