"""
FIXTRACE AI & Computer Vision Evaluation Framework
Evaluates across:
- Overall & per-class Precision, Recall, F1-score, Confusion Matrix, FPR, FNR
- Stress scenarios: poor_lighting, blurry, partially_obstructed, different_angle,
  present, missing, damaged, unrelated_scene
- Optional real/public YOLO test splits (if mounted via --public-test-dir / --indian-test-dir)
- Explicitly separates Synthetic, Public Dataset, Human-Annotated Indian Field, and Unavailable metrics.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np

AI_DIR = Path(__file__).resolve().parent
BACKEND_DIR = AI_DIR.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(AI_DIR / "dataset"))

from analyze_dataset import analyze_dataset  # noqa: E402
from validate_annotations import IMAGE_EXTS, VALID_CLASSES  # noqa: E402
from app.seed_demo import _draw_road_base, _render_scene_pair  # noqa: E402
from app.services.ai_service import run_verification_pipeline  # noqa: E402
from app.services.comparison_service import compare_before_after_images  # noqa: E402
from app.services.vision_service import detector_singleton  # noqa: E402

CATEGORIES = [
    "speed_limit_sign",
    "warning_sign",
    "chevron_sign",
    "road_markings",
    "pedestrian_crossing",
    "crash_barrier",
    "rumble_strips",
    "streetlight",
]


def _compute_binary_metrics(tp: int, fp: int, tn: int, fn: int) -> Dict[str, float]:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "false_negative_rate": round(fnr, 4),
    }


def _augment_blur(img: np.ndarray) -> np.ndarray:
    return cv2.GaussianBlur(img, (19, 19), 6.0)


def _augment_low_light(img: np.ndarray) -> np.ndarray:
    return np.clip(img.astype(np.float32) * 0.20, 0, 255).astype(np.uint8)


def _augment_angled(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    mat = cv2.getRotationMatrix2D((w / 2, h / 2), 9.0, 0.94)
    return cv2.warpAffine(img, mat, (w, h), borderMode=cv2.BORDER_REPLICATE)


def _augment_obstructed(img: np.ndarray) -> np.ndarray:
    out = img.copy()
    h, w = out.shape[:2]
    cv2.rectangle(out, (int(w * 0.48), int(h * 0.20)), (int(w * 0.85), int(h * 0.72)), (36, 62, 34), -1)
    return out


def _unrelated_road_scene() -> np.ndarray:
    img = _draw_road_base(night=False)
    cv2.circle(img, (120, 190), 55, (42, 88, 45), -1)
    cv2.rectangle(img, (320, 230), (430, 320), (65, 85, 115), -1)
    return img


def _evaluate_labelled_yolo_folder(split_dir: Path) -> Dict:
    """Evaluate pipeline on an external labelled YOLO split ({images/, labels/})."""
    img_dir = split_dir / "images"
    lbl_dir = split_dir / "labels"
    if not img_dir.exists() or not lbl_dir.exists():
        return {"status": "error", "detail": f"Missing images/ or labels/ in {split_dir}"}

    tp = fp = tn = fn = 0
    images = [p for p in img_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
    if not images:
        return {"status": "empty", "detail": f"No images found in {img_dir}"}

    for img_path in images:
        lbl_path = lbl_dir / f"{img_path.stem}.txt"
        present_classes = set()
        if lbl_path.exists():
            for line in lbl_path.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if len(parts) == 5:
                    cid = int(parts[0])
                    if cid in VALID_CLASSES:
                        present_classes.add(VALID_CLASSES[cid])

        target_cls = next(iter(present_classes), "speed_limit_sign")
        res = run_verification_pipeline(str(img_path), target_cls, use_gemini=False)
        pred_pos = res["verification_status"] in ("verified_visually", "partially_verified", "damaged")
        exp_pos = target_cls in present_classes

        if exp_pos and pred_pos:
            tp += 1
        elif not exp_pos and pred_pos:
            fp += 1
        elif not exp_pos and not pred_pos:
            tn += 1
        else:
            fn += 1

    return {
        "status": "evaluated",
        "image_count": len(images),
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "metrics": _compute_binary_metrics(tp, fp, tn, fn),
    }


def run_evaluation(
    public_test_dir: Optional[Path] = None,
    indian_test_dir: Optional[Path] = None,
    dataset_leakage_dir: Optional[Path] = None,
) -> Dict:
    cases: List[Dict] = []
    with tempfile.TemporaryDirectory(prefix="fixtrace_eval_") as tmp:
        tmp_dir = Path(tmp)

        for cat in CATEGORIES:
            img_pos = _render_scene_pair(cat, "after")
            p_pos = tmp_dir / f"{cat}_present.jpg"
            cv2.imwrite(str(p_pos), img_pos)
            cases.append({"category": cat, "scenario": "present", "expected_present": True, "path": str(p_pos)})

            img_miss = _render_scene_pair(cat, "before")
            p_miss = tmp_dir / f"{cat}_missing.jpg"
            cv2.imwrite(str(p_miss), img_miss)
            cases.append({"category": cat, "scenario": "missing", "expected_present": False, "path": str(p_miss)})

            img_dmg = _render_scene_pair(cat, "damaged")
            p_dmg = tmp_dir / f"{cat}_damaged.jpg"
            cv2.imwrite(str(p_dmg), img_dmg)
            cases.append(
                {
                    "category": cat,
                    "scenario": "damaged",
                    "expected_present": False if cat in ("chevron_sign", "road_markings", "streetlight") else True,
                    "path": str(p_dmg),
                }
            )

            p_ang = tmp_dir / f"{cat}_angled.jpg"
            cv2.imwrite(str(p_ang), _augment_angled(img_pos))
            cases.append({"category": cat, "scenario": "different_angle", "expected_present": True, "path": str(p_ang)})

            p_unrel = tmp_dir / f"{cat}_unrelated.jpg"
            cv2.imwrite(str(p_unrel), _unrelated_road_scene())
            cases.append({"category": cat, "scenario": "unrelated_scene", "expected_present": False, "path": str(p_unrel)})

            p_dark = tmp_dir / f"{cat}_dark.jpg"
            cv2.imwrite(str(p_dark), _augment_low_light(img_pos))
            cases.append(
                {
                    "category": cat,
                    "scenario": "poor_lighting",
                    "expected_present": False if cat != "streetlight" else True,
                    "path": str(p_dark),
                }
            )

            p_blur = tmp_dir / f"{cat}_blur.jpg"
            cv2.imwrite(str(p_blur), _augment_blur(img_pos))
            cases.append({"category": cat, "scenario": "blurry", "expected_present": True, "path": str(p_blur)})

            p_obs = tmp_dir / f"{cat}_obstructed.jpg"
            cv2.imwrite(str(p_obs), _augment_obstructed(img_pos))
            cases.append(
                {
                    "category": cat,
                    "scenario": "partially_obstructed",
                    "expected_present": False if cat in ("speed_limit_sign", "warning_sign", "crash_barrier") else True,
                    "path": str(p_obs),
                }
            )

        tp = fp = tn = fn = 0
        stress_flagged_for_review = 0
        stress_total = 0
        per_cat_counts = {c: {"tp": 0, "fp": 0, "tn": 0, "fn": 0} for c in CATEGORIES}
        per_scen_counts: Dict[str, Dict[str, int]] = {}

        for c in cases:
            res = run_verification_pipeline(
                after_path=c["path"],
                expected_infrastructure=c["category"],
                before_path=None,
                use_gemini=False,
            )
            predicted_present = res["verification_status"] in ("verified_visually", "partially_verified", "damaged")

            if c["scenario"] in ("poor_lighting", "blurry", "partially_obstructed"):
                stress_total += 1
                if res["requires_human_review"] or res["verification_status"] in (
                    "requires_human_inspection",
                    "not_detected",
                    "partially_verified",
                ):
                    stress_flagged_for_review += 1

            sc = per_scen_counts.setdefault(
                c["scenario"], {"tp": 0, "fp": 0, "tn": 0, "fn": 0, "human_review_flagged": 0}
            )
            if res["requires_human_review"]:
                sc["human_review_flagged"] += 1

            exp = c["expected_present"]
            if exp and predicted_present:
                tp += 1
                per_cat_counts[c["category"]]["tp"] += 1
                sc["tp"] += 1
            elif not exp and predicted_present:
                fp += 1
                per_cat_counts[c["category"]]["fp"] += 1
                sc["fp"] += 1
            elif not exp and not predicted_present:
                tn += 1
                per_cat_counts[c["category"]]["tn"] += 1
                sc["tn"] += 1
            else:
                fn += 1
                per_cat_counts[c["category"]]["fn"] += 1
                sc["fn"] += 1

        # Homography alignment check on angled before/after pair
        b_img = _render_scene_pair("speed_limit_sign", "before")
        a_img = _augment_angled(_render_scene_pair("speed_limit_sign", "after"))
        b_path = tmp_dir / "homog_b.jpg"
        a_path = tmp_dir / "homog_a.jpg"
        cv2.imwrite(str(b_path), b_img)
        cv2.imwrite(str(a_path), a_img)
        b_det = detector_singleton.inspect_image(str(b_path), "speed_limit_sign")["detections"]
        a_det = detector_singleton.inspect_image(str(a_path), "speed_limit_sign")["detections"]
        comp = compare_before_after_images(str(b_path), str(a_path), b_det, a_det, "speed_limit_sign")

    per_class_report = {
        cat: {**counts, **_compute_binary_metrics(counts["tp"], counts["fp"], counts["tn"], counts["fn"])}
        for cat, counts in per_cat_counts.items()
    }
    per_scenario_report = {
        scen: {**counts, **_compute_binary_metrics(counts["tp"], counts["fp"], counts["tn"], counts["fn"])}
        for scen, counts in per_scen_counts.items()
    }

    leakage_report = (
        analyze_dataset(dataset_leakage_dir)
        if dataset_leakage_dir and dataset_leakage_dir.exists()
        else {"status": "not_run_no_prepared_dataset_mounted"}
    )

    return {
        "model_metadata": {
            "model_name": detector_singleton.model_name,
            "model_version": detector_singleton.model_version,
            "has_custom_indian_model": detector_singleton.has_custom_indian_model,
            "validated_on_real_indian_roads": False,
        },
        "1_synthetic_benchmark_results": {
            "disclaimer": "Measured on a 64-case controlled synthetic and augmented test suite. Does NOT represent real-world Indian highway field accuracy.",
            "total_test_cases": len(cases),
            "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
            "overall_metrics": {
                **_compute_binary_metrics(tp, fp, tn, fn),
                "stress_review_escalation_rate": round(stress_flagged_for_review / max(stress_total, 1), 4),
            },
            "per_class_performance": per_class_report,
            "per_scenario_performance": per_scenario_report,
            "homography_angled_comparison_check": {
                "alignment_method": comp["alignment_method"],
                "homography_inliers": comp["homography_inliers"],
                "viewpoint_aligned": comp["viewpoint_aligned"],
                "before_target_count": comp["before_target_count"],
                "after_target_count": comp["after_target_count"],
            },
        },
        "2_public_dataset_evaluation_results": (
            _evaluate_labelled_yolo_folder(public_test_dir)
            if public_test_dir
            else {
                "status": "not_run_no_public_dataset_mounted",
                "instructions": "Pass --public-test-dir path/to/split (containing images/ and labels/) after acquiring MTSD/IDD/Kaggle data.",
            }
        ),
        "3_human_annotated_indian_road_evaluation_results": (
            _evaluate_labelled_yolo_folder(indian_test_dir)
            if indian_test_dir
            else {
                "status": "not_run_no_indian_field_dataset_mounted",
                "instructions": "Pass --indian-test-dir path/to/indian_audit_test after annotating field audit images.",
            }
        ),
        "4_unavailable_or_unverified_metrics": [
            "Real-world Indian National/State Highway field mAP@0.5 and mAP@0.5:0.95",
            "Night-time IRC-67 retroreflectivity visibility accuracy",
            "Speed-limit numeric legend OCR accuracy (e.g., 40 vs 60 vs 80 km/h)",
            "Monsoon/fog rural road generalization error rate",
        ],
        "dataset_leakage_check": leakage_report,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FIXTRACE AI Evaluation Harness")
    parser.add_argument("--public-test-dir", type=Path, default=None)
    parser.add_argument("--indian-test-dir", type=Path, default=None)
    parser.add_argument("--dataset-dir", type=Path, default=None, help="Prepared dataset root for cross-split leakage check")
    args = parser.parse_args()

    out = run_evaluation(
        public_test_dir=args.public_test_dir,
        indian_test_dir=args.indian_test_dir,
        dataset_leakage_dir=args.dataset_dir,
    )
    print(json.dumps(out, indent=2))
