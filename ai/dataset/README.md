# FIXTRACE Dataset Engineering Pipeline (`ai/dataset/`)

This directory implements a reproducible, license-aware dataset preparation, validation, and quality analysis workflow for FIXTRACE's 8 Indian road safety infrastructure classes.

## Canonical Class IDs (`0`–`7`)

| ID | Class Name | Description |
| --- | --- | --- |
| `0` | `speed_limit_sign` | IRC-67 circular speed-limit regulatory sign |
| `1` | `warning_sign` | IRC-67 triangular/cautionary warning sign |
| `2` | `chevron_sign` | IRC-67 curve alignment chevron board |
| `3` | `crash_barrier` | IRC-119 W-beam or concrete roadside crash barrier |
| `4` | `rumble_strips` | IRC-99 transverse speed-calming rumble strip array |
| `5` | `road_markings` | IRC-35 edge lines, centerlines, and stop lines |
| `6` | `pedestrian_crossing` | IRC-35 zebra pedestrian crossing |
| `7` | `streetlight` | Highway / junction luminaire pole and head |

---

## Manual Dataset Acquisition (Restricted / Login-Gated Sources)

FIXTRACE does **not** bypass portals, terms-of-service, or non-commercial licenses. Acquire external datasets manually through official portals:

1. **India Driving Dataset (IDD):**
   - Register and accept the IIIT Hyderabad End-User License Agreement at `https://idd.insaan.iiit.ac.in/`.
   - Extract images and JSON annotations to `ai/datasets/raw/idd/`.
2. **Mapillary Traffic Sign Dataset (MTSD):**
   - Log in at `https://www.mapillary.com/dataset/trafficsign` and accept the CC BY-NC-SA / Research Use terms.
   - Extract images and JSON annotations to `ai/datasets/raw/mtsd/`.
3. **Kaggle Indian Road Sign YOLO Dataset (MIT License):**
   - Download via Kaggle UI or authenticated Kaggle CLI (`kaggle datasets download ...`) into `ai/datasets/raw/kaggle_indian_signs/`.
4. **Custom FIXTRACE Indian Audit Captures:**
   - Place field-captured and human-annotated JPG/PNG images + YOLO `.txt` labels into `ai/datasets/raw/fixtrace_audit/{images,labels}/` with a `provenance.json` metadata record.

---

## Pipeline Commands

### 1. Prepare, Deduplicate, Convert & Split Dataset
```powershell
backend\.venv\Scripts\python.exe ai\dataset\prepare_dataset.py `
  --source-dir ai\datasets\raw\custom_sample `
  --output-dir ai\datasets\prepared `
  --source-name "Custom Indian Road Audit" `
  --license "CC-BY-4.0" `
  --seed 42
```

### 2. Validate Annotations & Check Format Integrity
```powershell
backend\.venv\Scripts\python.exe ai\dataset\validate_annotations.py `
  --dataset-dir ai\datasets\prepared
```

### 3. Analyze Class Balance, Image Quality & Leakage
```powershell
backend\.venv\Scripts\python.exe ai\dataset\analyze_dataset.py `
  --dataset-dir ai\datasets\prepared
```
