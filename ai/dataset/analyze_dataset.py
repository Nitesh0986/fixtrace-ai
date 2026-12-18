"""
FIXTRACE Dataset Analyzer
Computes:
- Per-class bounding box counts across train/val/test splits
- Image quality distribution (brightness, contrast, sharpness, low-light ratio)
- Cross-split leakage check via SHA-256 and perceptual dHash similarity
"""
import argparse
import hashlib
import json
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np

from prepare_dataset import compute_dhash, hamming_distance_hex
from validate_annotations import IMAGE_EXTS, VALID_CLASSES


def analyze_dataset(dataset_dir: Path) -> Dict:
    split_stats: Dict[str, Dict] = {}
    hashes_by_split: Dict[str, List[Tuple[str, str, str]]] = {}

    for split in ("train", "val", "test"):
        img_dir = dataset_dir / split / "images"
        lbl_dir = dataset_dir / split / "labels"
        if not img_dir.exists():
            continue

        class_counts = {name: 0 for name in VALID_CLASSES.values()}
        brightness_vals: List[float] = []
        sharpness_vals: List[float] = []
        low_light_count = 0
        blurry_count = 0
        box_areas: List[float] = []
        split_hashes = []

        images = sorted([p for p in img_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS])
        for img_path in images:
            sha = hashlib.sha256(img_path.read_bytes()).hexdigest()
            dhash = compute_dhash(img_path)
            split_hashes.append((img_path.name, sha, dhash))

            gray = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
            if gray is not None:
                b = float(np.mean(gray))
                s = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                brightness_vals.append(b)
                sharpness_vals.append(s)
                if b < 50.0:
                    low_light_count += 1
                if s < 35.0:
                    blurry_count += 1

            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            if lbl_path.exists():
                for line in lbl_path.read_text(encoding="utf-8").splitlines():
                    parts = line.strip().split()
                    if len(parts) == 5:
                        cid = int(parts[0])
                        w, h = float(parts[3]), float(parts[4])
                        cname = VALID_CLASSES.get(cid, f"unknown_{cid}")
                        class_counts[cname] = class_counts.get(cname, 0) + 1
                        box_areas.append(w * h)

        hashes_by_split[split] = split_hashes
        split_stats[split] = {
            "image_count": len(images),
            "total_boxes": sum(class_counts.values()),
            "class_distribution": class_counts,
            "mean_brightness": round(float(np.mean(brightness_vals)), 2) if brightness_vals else 0.0,
            "mean_sharpness": round(float(np.mean(sharpness_vals)), 2) if sharpness_vals else 0.0,
            "low_light_images": low_light_count,
            "blurry_images": blurry_count,
            "mean_normalized_box_area": round(float(np.mean(box_areas)), 4) if box_areas else 0.0,
        }

    # Check cross-split duplicate / near-duplicate leakage
    leakage_pairs = []
    split_names = list(hashes_by_split.keys())
    for i in range(len(split_names)):
        for j in range(i + 1, len(split_names)):
            s1, s2 = split_names[i], split_names[j]
            for n1, sha1, dh1 in hashes_by_split[s1]:
                for n2, sha2, dh2 in hashes_by_split[s2]:
                    if sha1 == sha2 or hamming_distance_hex(dh1, dh2) <= 3:
                        leakage_pairs.append({"split_a": s1, "file_a": n1, "split_b": s2, "file_b": n2})

    return {
        "dataset_dir": str(dataset_dir),
        "splits": split_stats,
        "cross_split_leakage_count": len(leakage_pairs),
        "cross_split_leakage_examples": leakage_pairs[:10],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze FIXTRACE YOLO dataset quality and leakage")
    parser.add_argument("--dataset-dir", required=True)
    args = parser.parse_args()
    print(json.dumps(analyze_dataset(Path(args.dataset_dir)), indent=2))
