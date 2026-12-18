import sys
from pathlib import Path
import cv2
import numpy as np

AI_DIR = Path(__file__).resolve().parents[2] / "ai"
sys.path.insert(0, str(AI_DIR))
sys.path.insert(0, str(AI_DIR / "dataset"))

from analyze_dataset import analyze_dataset  # noqa: E402
from prepare_dataset import prepare_dataset  # noqa: E402
from validate_annotations import validate_yolo_dataset, validate_yolo_label_file  # noqa: E402
from app.seed_demo import _render_scene_pair  # noqa: E402
from app.services.ai_service import run_verification_pipeline  # noqa: E402
from app.services.vision_service import RoadVisionDetector  # noqa: E402


def test_dataset_annotation_validation_and_dedup(tmp_path: Path):
    raw_dir = tmp_path / "raw"
    (raw_dir / "images").mkdir(parents=True)
    (raw_dir / "labels").mkdir(parents=True)

    # Create 5 distinct synthetic images + 1 exact duplicate
    for idx in range(5):
        img = _render_scene_pair("speed_limit_sign", "after")
        # Vary color bar slightly so each image has a distinct dHash
        cv2.rectangle(img, (20 + idx * 45, 20), (50 + idx * 45, 50), (idx * 45, 200, 100), -1)
        cv2.imwrite(str(raw_dir / "images" / f"sample_{idx}.jpg"), img)
        (raw_dir / "labels" / f"sample_{idx}.txt").write_text("0 0.770000 0.320000 0.120000 0.180000\n", encoding="utf-8")

    # Add exact duplicate of sample_0
    dup_bytes = (raw_dir / "images" / "sample_0.jpg").read_bytes()
    (raw_dir / "images" / "sample_0_dup.jpg").write_bytes(dup_bytes)
    (raw_dir / "labels" / "sample_0_dup.txt").write_text("0 0.770000 0.320000 0.120000 0.180000\n", encoding="utf-8")

    out_dir = tmp_path / "prepared"
    manifest = prepare_dataset(
        source_dir=raw_dir,
        output_dir=out_dir,
        source_name="Unit Test Dataset",
        license_name="CC0",
        seed=42,
    )
    assert manifest["deduplication"]["exact_duplicates_removed"] == 1
    assert manifest["validation"]["valid"] is True

    analysis = analyze_dataset(out_dir)
    assert analysis["cross_split_leakage_count"] == 0

    # Test invalid YOLO annotation detection
    bad_lbl = tmp_path / "bad.txt"
    bad_lbl.write_text("99 1.5 0.5 0.2 0.2\n", encoding="utf-8")
    errs, boxes = validate_yolo_label_file(bad_lbl)
    assert len(errs) == 1
    assert boxes == 0

    # Test missing dir validation
    missing_val = validate_yolo_dataset(tmp_path / "does_not_exist")
    assert missing_val["valid"] is False


def test_missing_weights_and_model_load_failure_fallback(tmp_path: Path, monkeypatch):
    det = RoadVisionDetector()
    # Point to nonexistent weights
    monkeypatch.setattr(det.settings, "CUSTOM_INDIAN_MODEL_PATH", str(tmp_path / "missing_custom.pt"))
    monkeypatch.setattr(det.settings, "YOLO_MODEL_PATH", str(tmp_path / "missing_coco.pt"))
    monkeypatch.setattr(det.settings, "ENABLE_YOLO", True)

    status_info = det.get_model_status()
    assert status_info["custom_indian_model_available"] is False
    assert status_info["opencv_fallback_active"] is True
    assert status_info["validated_on_real_indian_roads"] is False

    # Simulate corrupt .pt weight file load failure -> must fall back cleanly to OpenCV
    corrupt_pt = tmp_path / "corrupt.pt"
    corrupt_pt.write_bytes(b"not-a-valid-pytorch-checkpoint")
    monkeypatch.setattr(det.settings, "YOLO_MODEL_PATH", str(corrupt_pt))
    det._yolo_attempted = False
    assert det._get_yolo() is None


def test_unsupported_class_and_prediction_metadata(tmp_path: Path, client):
    img = _render_scene_pair("speed_limit_sign", "after")
    img_path = tmp_path / "scene.jpg"
    cv2.imwrite(str(img_path), img)

    res = run_verification_pipeline(
        after_path=str(img_path),
        expected_infrastructure="experimental_solar_catseye",
        use_gemini=False,
    )
    assert res["requires_human_review"] is True
    assert "unsupported_infrastructure_class" in res["uncertainty_flags"]
    assert "unvalidated_model_version_not_field_verified" in res["uncertainty_flags"]
    assert res["model_source"] in ("opencv_heuristic_fallback", "coco_yolo_plus_opencv", "custom_indian_yolo")
    assert res["validated_on_real_indian_roads"] is False

    # Check API model-status endpoint
    api_status = client.get("/api/verification/model-status")
    assert api_status.status_code == 200
    body = api_status.json()
    assert len(body["supported_classes"]) >= 8
    assert "speed_limit_sign" in body["supported_classes"]
    assert body["validated_on_real_indian_roads"] is False
