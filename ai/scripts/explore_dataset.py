"""Dataset exploration report: class counts, image sizes, colour modes, unreadable and duplicate files.

Usage:  python scripts/explore_dataset.py data/raw --out reports/exploration.md
Reads images only; never changes them.
"""
from __future__ import annotations

import argparse
import hashlib
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, UnidentifiedImageError

EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def scan(root: Path) -> dict:
    per_class: Counter[str] = Counter()
    sizes: dict[str, list[tuple[int, int]]] = defaultdict(list)
    modes: Counter[str] = Counter()
    unreadable: list[str] = []
    hashes: dict[str, list[str]] = defaultdict(list)
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in EXTS:
            continue
        cls = p.relative_to(root).parts[0] if len(p.relative_to(root).parts) > 1 else "(unclassified)"
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                sizes[cls].append(im.size)
                modes[im.mode] += 1
        except (UnidentifiedImageError, OSError):
            unreadable.append(str(p.relative_to(root)))
            continue
        per_class[cls] += 1
        hashes[hashlib.sha1(p.read_bytes()).hexdigest()].append(str(p.relative_to(root)))
    dups = [v for v in hashes.values() if len(v) > 1]
    return {"per_class": per_class, "sizes": sizes, "modes": modes, "unreadable": unreadable, "duplicates": dups}


def report(stats: dict, root: Path) -> str:
    total = sum(stats["per_class"].values())
    lines = [f"# Dataset exploration — `{root}`", "", f"Readable images: **{total}**", "",
             "| Class | Images | Share | Median size (w×h) |", "|---|---:|---:|---|"]
    for cls, n in stats["per_class"].most_common():
        ws = [w for w, _ in stats["sizes"][cls]]
        hs = [h for _, h in stats["sizes"][cls]]
        med = f"{int(statistics.median(ws))}×{int(statistics.median(hs))}" if ws else "—"
        lines.append(f"| {cls} | {n} | {n / total:.1%} | {med} |" if total else f"| {cls} | {n} | — | {med} |")
    if stats["per_class"]:
        most, least = stats["per_class"].most_common()[0][1], stats["per_class"].most_common()[-1][1]
        lines += ["", f"Imbalance ratio (largest / smallest class): **{most / max(least, 1):.1f}**"]
    lines += ["", "Colour modes: " + ", ".join(f"{m}: {n}" for m, n in stats["modes"].most_common()) if stats["modes"] else "",
              "", f"Unreadable files: **{len(stats['unreadable'])}**"]
    lines += [f"- {u}" for u in stats["unreadable"][:50]]
    lines += ["", f"Exact duplicate groups: **{len(stats['duplicates'])}**"]
    lines += [f"- {', '.join(g)}" for g in stats["duplicates"][:50]]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", type=Path, default=Path("reports/exploration.md"))
    a = ap.parse_args(argv)
    if not a.root.is_dir():
        print(f"Not a folder: {a.root}", file=sys.stderr)
        return 2
    text = report(scan(a.root), a.root)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
