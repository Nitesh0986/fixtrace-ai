# FIXTRACE — AI & Computer Vision Pipeline

FIXTRACE implements a **modular, transparent, human-reviewed computer vision pipeline** (`backend/app/services/`) paired with an offline dataset & evaluation suite (`ai/`). It never claims autonomous road-safety certification from visual imagery alone.

---

## 1. End-to-End Inference Pipeline

1. **Upload Validation (`backend/app/utils/file_validation.py`):**
   - Validates MIME type, magic-byte file signature, and size (`MAX_UPLOAD_SIZE_MB`, default 10 MB).
   - Computes SHA-256 evidence digest for integrity tracking (`image_hash`).
2. **Metadata Extraction & Privacy (`backend/app/utils/image_processing.py`):**
   - Reads self-reported EXIF timestamp and GPS coordinates when present (marked explicitly as non-tamper-proof).
   - Re-encodes uploaded images cleanly with EXIF metadata stripped from stored files.
   - Measures image resolution, Laplacian blur variance, mean brightness, and contrast diagnostics.
3. **Multi-Stage Infrastructure Detector (`backend/app/services/vision_service.py`):**
   - **Stage A — Custom Indian Road Weights (`CUSTOM_INDIAN_MODEL_PATH`):** Checked first if `ENABLE_YOLO=true` and custom `.pt` weights exist. Currently **not bundled** (`model_validation_status` remains explicitly unvalidated on Indian roads until field-trained).
   - **Stage B — General Pretrained YOLO (`YOLO_MODEL_PATH`, e.g., `yolov8n.pt`):** Optional COCO-pretrained Ultralytics detector (handles general traffic/stop signs, not specialized Indian highway signs/rumble strips/crash barriers).
   - **Stage C — OpenCV Heuristic Fallback (`OpenCV-Road-Heuristic-Inspector v1.1.0`):** Deterministic HSV color segmentation, edge density, Hough lines/circles, and shape geometry heuristics tailored as a transparent fallback when specialized weights are unavailable.
4. **Before-and-After Comparison (`backend/app/services/comparison_service.py`):**
   - Extracts ORB keypoints and applies RANSAC homography alignment across inspection dates and viewing angle shifts.
   - Computes Structural Similarity Index (SSIM) on aligned frames alongside object presence deltas.
   - Prevents declaring infrastructure damaged purely from low pixel similarity caused by camera movement or lighting changes.
5. **Orchestration & Responsible AI Escalation (`backend/app/services/ai_service.py`):**
   - Optional `GEMINI_API_KEY` multimodal interpretation when configured (gracefully bypassed if absent or unreachable).
   - Assigns state: `VERIFIED_VISUALLY`, `PARTIALLY_VERIFIED`, `NOT_DETECTED`, `DAMAGED`, or `REQUIRES_HUMAN_INSPECTION`.
   - Automatically triggers human review escalation on low brightness, motion blur, unsupported classes, unvalidated weights, or ambiguous comparison changes.

---

## 2. Dataset & Training Workflow (`ai/`)

| File | Purpose |
|---|---|
| `ai/dataset/prepare_dataset.py` | Image ingestion, duplicate detection, stratified train/val/test split generation |
| `ai/dataset/validate_annotations.py` | YOLO bounding-box label range & geometry checks |
| `ai/dataset/analyze_dataset.py` | Per-class distributions and image resolution/lighting audit |
| `ai/train.py` & `ai/config.yaml` | Configurable Ultralytics YOLO training scaffold with reproducible seeds |
| `ai/evaluation.py` | Precision, recall, F1, confusion matrix, FPR/FNR, and adverse-condition stress tests |

See [docs/INDIAN_ROAD_DATASETS.md](INDIAN_ROAD_DATASETS.md) and [ai/REAL_WORLD_VALIDATION_PLAN.md](../ai/REAL_WORLD_VALIDATION_PLAN.md) for dataset licensing notes (IDD, MTSD) and real-world validation methodology.

---

## 3. Known Limitations

- Controlled synthetic benchmark metrics (64 synthetic images in `ai/evaluation.py`: Precision `0.8235`, Recall `0.8000`, F1 `0.8116`, stress escalation `95.8%`) **do not establish real-world Indian highway detection accuracy**.
- OpenCV heuristics and COCO-pretrained YOLO cannot detect IRC compliance, sign retroreflectivity, soil anchorage stability, or speed reduction impact.
- See [docs/RESPONSIBLE_AI.md](RESPONSIBLE_AI.md) for complete guardrails.
