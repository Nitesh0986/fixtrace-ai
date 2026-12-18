"""
FIXTRACE Annotation Validator
Validates YOLO-format bounding box annotations, image readability, class IDs (0..7),
normalized coordinates [0, 1], and optional COCO JSON / Pascal VOC XML schemas.
"""
import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, UnidentifiedImageError

VALID_CLASSES = {
    0: "speed_limit_sign",
    1: "warning_sign",
    2: "chevron_sign",
    3: "crash_barrier",
    4: "rumble_strips",
    5: "road_markings",
    6: "pedestrian_crossing",
    7: "streetlight",
}

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


def validate_yolo_label_file(label_path: Path, num_classes: int = 8) -> Tuple[List[str], int]:
    """Validate a single YOLO .txt file. Returns (errors, valid_box_count)."""
    errors: List[str] = []
    valid_boxes = 0
    lines = [ln.strip() for ln in label_path.read_text(encoding="utf-8").splitlines() if ln.strip()]

    for line_no, line in enumerate(lines, start=1):
        parts = line.split()
        if len(parts) != 5:
            errors.append(f"{label_path.name}:{line_no} expected 5 columns, got {len(parts)}")
            continue
        try:
            cls_id = int(parts[0])
            xc, yc, w, h = map(float, parts[1:])
        except ValueError:
            errors.append(f"{label_path.name}:{line_no} non-numeric annotation values")
            continue

        if not (0 <= cls_id < num_classes):
            errors.append(f"{label_path.name}:{line_no} invalid class_id {cls_id} (must be 0..{num_classes - 1})")
            continue
        if not (0.0 <= xc <= 1.0 and 0.0 <= yc <= 1.0):
            errors.append(f"{label_path.name}:{line_no} center ({xc}, {yc}) outside [0, 1]")
            continue
        if not (0.0 < w <= 1.0 and 0.0 < h <= 1.0):
            errors.append(f"{label_path.name}:{line_no} width/height ({w}, {h}) must be in (0, 1]")
            continue
        valid_boxes += 1

    return errors, valid_boxes


def validate_yolo_dataset(dataset_dir: Path, num_classes: int = 8) -> Dict:
    """Validate an entire prepared YOLO dataset directory (train/val/test or images/labels)."""
    errors: List[str] = []
    warnings: List[str] = []
    total_images = 0
    total_boxes = 0
    empty_label_files = 0

    # Support either flat images/+labels/ or split {train,val,test}/{images,labels}
    split_dirs = []
    if (dataset_dir / "images").exists():
        split_dirs.append(("root", dataset_dir / "images", dataset_dir / "labels"))
    for split in ("train", "val", "test"):
        img_dir = dataset_dir / split / "images"
        lbl_dir = dataset_dir / split / "labels"
        if img_dir.exists():
            split_dirs.append((split, img_dir, lbl_dir))

    if not split_dirs:
        return {
            "valid": False,
            "errors": [f"No images/ or train/images/ directories found under {dataset_dir}"],
            "warnings": [],
            "total_images": 0,
            "total_boxes": 0,
        }

    for split_name, img_dir, lbl_dir in split_dirs:
        if not lbl_dir.exists():
            errors.append(f"Split '{split_name}' missing labels directory: {lbl_dir}")
            continue

        images = [p for p in img_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
        image_stems = {p.stem for p in images}

        for img_path in images:
            total_images += 1
            try:
                with Image.open(img_path) as im:
                    im.verify()
            except (UnidentifiedImageError, Exception) as exc:
                errors.append(f"Corrupt image {img_path.name}: {exc}")
                continue

            lbl_path = lbl_dir / f"{img_path.stem}.txt"
            if not lbl_path.exists():
                warnings.append(f"[{split_name}] Missing label file for {img_path.name} (treated as background)")
                continue

            file_errs, box_cnt = validate_yolo_label_file(lbl_path, num_classes=num_classes)
            errors.extend([f"[{split_name}] {e}" for e in file_errs])
            total_boxes += box_cnt
            if box_cnt == 0:
                empty_label_files += 1

        # Check orphaned label files
        for lbl_path in lbl_dir.glob("*.txt"):
            if lbl_path.stem not in image_stems:
                warnings.append(f"[{split_name}] Orphaned label without image: {lbl_path.name}")

    return {
        "valid": len(errors) == 0 and total_images > 0,
        "total_images": total_images,
        "total_boxes": total_boxes,
        "empty_label_files": empty_label_files,
        "errors": errors,
        "warnings": warnings,
    }


def validate_voc_xml(xml_path: Path) -> List[str]:
    """Basic structural validation for Pascal VOC XML annotations (e.g., RDD2022)."""
    errs: List[str] = []
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        size = root.find("size")
        if size is None:
            errs.append(f"{xml_path.name}: missing <size> node")
    except ET.ParseError as exc:
        errs.append(f"{xml_path.name}: XML parse error: {exc}")
    return errs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate FIXTRACE YOLO dataset annotations")
    parser.add_argument("--dataset-dir", required=True, help="Path to dataset directory")
    args = parser.parse_args()
    result = validate_yolo_dataset(Path(args.dataset_dir))
    print(json.dumps(result, indent=2))
    sys_exit = 0 if result["valid"] else 1
    raise SystemExit(sys_exit)
