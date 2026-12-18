"""
FIXTRACE Dataset Preparation Pipeline
Supports:
- Image ingestion (YOLO images/+labels/ or COCO JSON format)
- Mapping external labels to FIXTRACE's 8-class Indian road infrastructure taxonomy
- Perceptual dHash near-duplicate detection to prevent train/val/test leakage
- Deterministic seeded train/val/test splitting
- Provenance & licensing manifest generation + Ultralytics dataset.yaml export
"""
import argparse
import hashlib
import json
import random
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from validate_annotations import IMAGE_EXTS, VALID_CLASSES, validate_yolo_dataset

# Example mappings from common external dataset labels into FIXTRACE class IDs
EXTERNAL_CLASS_MAPPING = {
    "speed_limit_sign": 0,
    "speed_limit": 0,
    "regulatory_speed": 0,
    "warning_sign": 1,
    "warning": 1,
    "cautionary": 1,
    "chevron_sign": 2,
    "chevron": 2,
    "crash_barrier": 3,
    "guardrail": 3,
    "rumble_strips": 4,
    "rumble_strip": 4,
    "road_markings": 5,
    "lane_marking": 5,
    "pedestrian_crossing": 6,
    "crosswalk": 6,
    "zebra_crossing": 6,
    "streetlight": 7,
    "street_light": 7,
}


def compute_dhash(image_path: Path, hash_size: int = 8) -> str:
    """Compute a 64-bit difference hash (dHash) for near-duplicate image detection."""
    img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return hashlib.sha256(image_path.read_bytes()).hexdigest()[:16]
    resized = cv2.resize(img, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = "".join("1" if b else "0" for b in diff.flatten())
    return f"{int(bits, 2):016x}"


def hamming_distance_hex(h1: str, h2: str) -> int:
    try:
        return bin(int(h1, 16) ^ int(h2, 16)).count("1")
    except ValueError:
        return 64


def convert_coco_json_to_yolo(
    coco_json_path: Path,
    images_dir: Path,
    out_images_dir: Path,
    out_labels_dir: Path,
) -> Dict[str, int]:
    """Convert COCO JSON object annotations into FIXTRACE 8-class YOLO .txt files."""
    data = json.loads(coco_json_path.read_text(encoding="utf-8"))
    cat_to_fixtrace: Dict[int, int] = {}
    for cat in data.get("categories", []):
        name = str(cat.get("name", "")).strip().lower().replace(" ", "_")
        if name in EXTERNAL_CLASS_MAPPING:
            cat_to_fixtrace[cat["id"]] = EXTERNAL_CLASS_MAPPING[name]

    img_meta = {img["id"]: img for img in data.get("images", [])}
    anns_by_img: Dict[int, List[dict]] = {}
    for ann in data.get("annotations", []):
        if ann.get("category_id") in cat_to_fixtrace:
            anns_by_img.setdefault(ann["image_id"], []).append(ann)

    out_images_dir.mkdir(parents=True, exist_ok=True)
    out_labels_dir.mkdir(parents=True, exist_ok=True)

    converted = 0
    skipped = 0
    for img_id, info in img_meta.items():
        src_img = images_dir / info["file_name"]
        if not src_img.exists():
            skipped += 1
            continue
        w = float(info["width"])
        h = float(info["height"])
        lines = []
        for ann in anns_by_img.get(img_id, []):
            x, y, bw, bh = ann["bbox"]
            xc = min(max((x + bw / 2.0) / w, 0.0), 1.0)
            yc = min(max((y + bh / 2.0) / h, 0.0), 1.0)
            wn = min(max(bw / w, 1e-4), 1.0)
            hn = min(max(bh / h, 1e-4), 1.0)
            cls_id = cat_to_fixtrace[ann["category_id"]]
            lines.append(f"{cls_id} {xc:.6f} {yc:.6f} {wn:.6f} {hn:.6f}")

        shutil.copy2(src_img, out_images_dir / src_img.name)
        (out_labels_dir / f"{src_img.stem}.txt").write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        converted += 1

    return {"converted_images": converted, "skipped_missing": skipped}


def prepare_dataset(
    source_dir: Path,
    output_dir: Path,
    source_name: str,
    license_name: str,
    train_ratio: float = 0.7,
    val_ratio: float = 0.15,
    seed: int = 42,
    dedup_hamming_threshold: int = 4,
) -> Dict:
    """
    Ingest YOLO-structured source_dir ({images, labels}), deduplicate near-identical frames,
    split cleanly into train/val/test without leakage, write provenance manifest + dataset.yaml.
    """
    src_images_dir = source_dir / "images"
    src_labels_dir = source_dir / "labels"
    if not src_images_dir.exists() or not src_labels_dir.exists():
        raise FileNotFoundError(f"Expected {source_dir}/images and {source_dir}/labels directories.")

    if output_dir.exists():
        shutil.rmtree(output_dir)

    candidates = sorted([p for p in src_images_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])

    # Deduplicate exact SHA-256 and perceptual dHash near-duplicates
    seen_sha = set()
    kept_records: List[Tuple[Path, Optional[Path], str]] = []
    exact_dups = 0
    near_dups = 0
    kept_hashes: List[str] = []

    for img_path in candidates:
        sha = hashlib.sha256(img_path.read_bytes()).hexdigest()
        if sha in seen_sha:
            exact_dups += 1
            continue
        seen_sha.add(sha)

        dhash = compute_dhash(img_path)
        if any(hamming_distance_hex(dhash, prev) <= dedup_hamming_threshold for prev in kept_hashes):
            near_dups += 1
            continue
        kept_hashes.append(dhash)

        lbl = src_labels_dir / f"{img_path.stem}.txt"
        kept_records.append((img_path, lbl if lbl.exists() else None, dhash))

    rng = random.Random(seed)
    rng.shuffle(kept_records)

    n = len(kept_records)
    n_train = max(1, int(round(n * train_ratio))) if n >= 3 else n
    n_val = max(1, int(round(n * val_ratio))) if n >= 3 else 0
    if n_train + n_val >= n and n >= 3:
        n_val = max(1, n - n_train - 1)
    splits = {
        "train": kept_records[:n_train],
        "val": kept_records[n_train : n_train + n_val],
        "test": kept_records[n_train + n_val :],
    }

    split_counts = {}
    for split_name, recs in splits.items():
        img_out = output_dir / split_name / "images"
        lbl_out = output_dir / split_name / "labels"
        img_out.mkdir(parents=True, exist_ok=True)
        lbl_out.mkdir(parents=True, exist_ok=True)
        for img_path, lbl_path, _ in recs:
            shutil.copy2(img_path, img_out / img_path.name)
            if lbl_path:
                shutil.copy2(lbl_path, lbl_out / lbl_path.name)
            else:
                (lbl_out / f"{img_path.stem}.txt").write_text("", encoding="utf-8")
        split_counts[split_name] = len(recs)

    # Write Ultralytics dataset.yaml
    names_yaml = "\n".join(f"  {cid}: {cname}" for cid, cname in VALID_CLASSES.items())
    yaml_content = (
        f"path: {output_dir.resolve().as_posix()}\n"
        f"train: train/images\n"
        f"val: val/images\n"
        f"test: test/images\n\n"
        f"names:\n{names_yaml}\n"
    )
    (output_dir / "dataset.yaml").write_text(yaml_content, encoding="utf-8")

    # Write provenance & licensing manifest
    validation_summary = validate_yolo_dataset(output_dir)
    manifest = {
        "prepared_at": datetime.now(timezone.utc).isoformat(),
        "source_name": source_name,
        "license": license_name,
        "random_seed": seed,
        "deduplication": {
            "input_images": len(candidates),
            "exact_duplicates_removed": exact_dups,
            "near_duplicates_removed": near_dups,
            "kept_unique_images": len(kept_records),
        },
        "splits": split_counts,
        "validation": validation_summary,
    }
    (output_dir / "provenance_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prepare and deduplicate FIXTRACE YOLO dataset")
    parser.add_argument("--source-dir", required=True, help="Input directory containing images/ and labels/")
    parser.add_argument("--output-dir", required=True, help="Output directory for prepared splits")
    parser.add_argument("--source-name", default="Custom Road Audit Dataset")
    parser.add_argument("--license", default="Unspecified - Review Before Redistribution")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    res = prepare_dataset(
        source_dir=Path(args.source_dir),
        output_dir=Path(args.output_dir),
        source_name=args.source_name,
        license_name=args.license,
        seed=args.seed,
    )
    print(json.dumps(res, indent=2))
