"""
FIXTRACE Reproducible YOLO Training Pipeline
Validates dataset integrity and cross-split leakage prior to launching Ultralytics YOLO training,
tracks model version/provenance, and exports training & validation metrics.
"""
import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

AI_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(AI_DIR / "dataset"))

from analyze_dataset import analyze_dataset  # noqa: E402
from validate_annotations import validate_yolo_dataset  # noqa: E402


def run_training(config_path: Path, dry_run: bool = False) -> dict:
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    root_dir = AI_DIR.parent

    dataset_dir = root_dir / cfg["dataset_dir"]
    dataset_yaml = root_dir / cfg["dataset_yaml"]
    if not dataset_dir.exists() or not dataset_yaml.exists():
        raise FileNotFoundError(
            f"Prepared dataset not found at {dataset_dir}. Run ai/dataset/prepare_dataset.py first."
        )

    validation = validate_yolo_dataset(dataset_dir)
    if not validation["valid"]:
        raise ValueError(f"Dataset annotation validation failed: {validation['errors'][:5]}")

    analysis = analyze_dataset(dataset_dir)
    if analysis["cross_split_leakage_count"] > 0:
        raise ValueError(
            f"Detected {analysis['cross_split_leakage_count']} cross-split duplicate leaks. Fix dataset splits before training."
        )

    if dry_run:
        return {
            "status": "dry_run_passed",
            "config": cfg,
            "validation": validation,
            "analysis": analysis,
        }

    from ultralytics import YOLO

    model = YOLO(cfg["model_architecture"])
    results = model.train(
        data=str(dataset_yaml),
        epochs=int(cfg["epochs"]),
        imgsz=int(cfg["imgsz"]),
        batch=int(cfg["batch"]),
        seed=int(cfg["seed"]),
        device=cfg.get("device", "cpu"),
        workers=int(cfg.get("workers", 4)),
        patience=int(cfg.get("patience", 15)),
        optimizer=cfg.get("optimizer", "AdamW"),
        lr0=float(cfg.get("lr0", 0.001)),
        cos_lr=bool(cfg.get("cos_lr", True)),
        project=str(root_dir / cfg["output_dir"]),
        name=f"fixtrace_{cfg['model_version']}",
        exist_ok=True,
        deterministic=True,
    )

    val_metrics = model.val(data=str(dataset_yaml), split="val")
    metrics_summary = {
        "map50": round(float(getattr(val_metrics.box, "map50", 0.0)), 4),
        "map50_95": round(float(getattr(val_metrics.box, "map", 0.0)), 4),
        "precision": round(float(getattr(val_metrics.box, "mp", 0.0)), 4),
        "recall": round(float(getattr(val_metrics.box, "mr", 0.0)), 4),
    }

    save_dir = Path(results.save_dir)
    best_pt = save_dir / "weights" / "best.pt"
    export_path = root_dir / cfg["export_weights_path"]
    export_path.parent.mkdir(parents=True, exist_ok=True)
    if best_pt.exists():
        shutil.copy2(best_pt, export_path)

    registry_entry = {
        "model_name": "FIXTRACE-IndiaRoads-YOLO",
        "model_version": cfg["model_version"],
        "base_architecture": cfg["model_architecture"],
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "weights_path": str(export_path),
        "dataset_source": cfg.get("dataset_source", "Prepared Dataset"),
        "validated_on_real_indian_roads": bool(cfg.get("validated_on_real_indian_roads", False)),
        "hyperparameters": {
            "imgsz": cfg["imgsz"],
            "batch": cfg["batch"],
            "epochs": cfg["epochs"],
            "seed": cfg["seed"],
        },
        "validation_metrics": metrics_summary,
        "training_metrics_csv": str(save_dir / "results.csv"),
    }

    registry_path = root_dir / cfg["registry_path"]
    registry_path.write_text(json.dumps(registry_entry, indent=2), encoding="utf-8")
    (save_dir / "fixtrace_metrics_export.json").write_text(json.dumps(registry_entry, indent=2), encoding="utf-8")
    return registry_entry


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train FIXTRACE Indian Road Infrastructure YOLO model")
    parser.add_argument("--config", default=str(AI_DIR / "config.yaml"))
    parser.add_argument("--dry-run", action="store_true", help="Validate dataset, splits, and config without running training")
    args = parser.parse_args()

    output = run_training(Path(args.config), dry_run=args.dry_run)
    print(json.dumps(output, indent=2))
