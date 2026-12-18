# FIXTRACE AI & Computer Vision Module

## Directory Layout
- `dataset/`: Reproducible dataset ingestion, perceptual deduplication, annotation validation, and leakage analysis (`prepare_dataset.py`, `validate_annotations.py`, `analyze_dataset.py`).
- `models/`: Place optional pretrained Ultralytics weights (`yolov8n.pt` or custom Indian road weights `fixtrace_india_roads.pt`) here, plus `model_registry.json` produced by `train.py`.
- `datasets/`: Raw and prepared YOLO splits (`train/`, `val/`, `test/`).
- `config.yaml` & `train.py`: Reproducible Ultralytics YOLO training pipeline with pre-train leakage & annotation checks.
- `evaluation.py` & `EVALUATION_REPORT.md`: Precision/Recall/F1/Confusion Matrix/FPR/FNR evaluation harness separating synthetic, public, and real Indian road splits.
- `REAL_WORLD_VALIDATION_PLAN.md`: Field data collection and human-audit acceptance protocol.
- `scripts/inspect_local.py`: Standalone CLI utility to run the CV pipeline on local images.

## Supported Infrastructure Classes
1. `traffic_sign`
2. `speed_limit_sign`
3. `warning_sign`
4. `chevron_sign`
5. `road_markings`
6. `pedestrian_crossing`
7. `crash_barrier`
8. `rumble_strips`
9. `streetlight`

## Recommended Open Dataset Sources & Licenses (For Future Fine-Tuning)
- **COCO 2017** (CC BY 4.0) — Pretrained baseline (`yolov8n.pt`, Ultralytics AGPL-3.0 / Enterprise). Covers `stop sign`, `traffic light`, vehicles, pedestrians.
- **Mapillary Traffic Sign Dataset (MTSD)** (CC BY-NC-SA 4.0) — Global traffic sign bounding boxes for fine-tuning speed-limit and warning sign detectors.
- **Indian Driving Dataset (IDD)** (IIIT Hyderabad academic license) — Indian rural & highway road scenes for domain adaptation.
