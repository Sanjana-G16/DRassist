"""Inspect the on-disk DRassist dataset and print factual statistics."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image


SPLITS = ("train", "val", "test")
CLASSES = ("0", "1", "2", "3", "4")
GRADE_NAMES = {
    "0": "No DR (Grade 0)",
    "1": "Mild NPDR (Grade 1)",
    "2": "Moderate NPDR (Grade 2)",
    "3": "Severe NPDR (Grade 3)",
    "4": "Proliferative DR (Grade 4)",
}


def inspect(dataset_root: Path, sample_per_class: int = 20) -> dict:
    report: dict = {
        "dataset_root": str(dataset_root.resolve()),
        "labeling": "folder-based; folder names 0-4 map directly to DR grades 0-4",
        "grade_names": GRADE_NAMES,
        "splits": {},
        "notes": [
            "No separate CSV/metadata label file was found; labels are directory names.",
            "Grade names follow the standard 5-class ICDR scale matching folder 0-4.",
        ],
    }

    for split in SPLITS:
        split_dir = dataset_root / split
        split_info: dict = {"classes": {}, "total": 0, "extensions": {}}
        ext_all: Counter = Counter()
        for cls in CLASSES:
            cls_dir = split_dir / cls
            files = [p for p in cls_dir.iterdir() if p.is_file()] if cls_dir.is_dir() else []
            exts = Counter(p.suffix.lower() for p in files)
            dims: Counter = Counter()
            sampled = files if len(files) <= sample_per_class else random.sample(files, sample_per_class)
            unreadable = 0
            for path in sampled:
                try:
                    with Image.open(path) as im:
                        dims[f"{im.size[0]}x{im.size[1]}"] += 1
                except Exception:
                    unreadable += 1
            split_info["classes"][cls] = {
                "count": len(files),
                "grade_name": GRADE_NAMES[cls],
                "extensions": dict(exts),
                "sampled_dimensions": dict(dims),
                "sampled": len(sampled),
                "unreadable_in_sample": unreadable,
            }
            split_info["total"] += len(files)
            ext_all.update(exts)
        split_info["extensions"] = dict(ext_all)
        report["splits"][split] = split_info

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect DRassist retinal dataset")
    parser.add_argument(
        "--dataset",
        default=str(Path(__file__).resolve().parents[1] / "dataset"),
        help="Path to dataset root containing train/val/test",
    )
    parser.add_argument("--json-out", default="", help="Optional JSON output path")
    args = parser.parse_args()

    report = inspect(Path(args.dataset))
    print(json.dumps(report, indent=2))
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Wrote {out}")


if __name__ == "__main__":
    main()
