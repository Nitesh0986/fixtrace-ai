# FIXTRACE — Complete Technical Audit Report

**Audit Date:** 2026-12-15  
**Scope:** Full-stack audit of `frontend/`, `backend/`, `ai/`, `demo/`, `docs/`, `docker-compose.yml`, and `README.md`.

---

## Executive Summary

A full codebase, architecture, security, AI/CV, database, and UI/UX audit was executed against the existing FIXTRACE implementation. **11 concrete engineering issues** were identified (**0 Critical**, **5 High**, **4 Medium**, **2 Low**). All **9 High and Medium issues** were fixed and verified through automated tests, production builds, and live endpoint checks; the 2 Low-priority items are documented below with clear mitigation paths.

---

## Issue Inventory & Resolution Status

| ID | Severity | Area | Finding | Resolution Status |
| --- | --- | --- | --- | --- |
| **AUD-01** | **HIGH** | Security / Config | `backend/app/core/config.py` allowed `ENVIRONMENT=production` to boot with the default development `SECRET_KEY`, enabling JWT token forgery if misconfigured. | **FIXED** — Added Pydantic `@model_validator` rejecting startup in `production` when `SECRET_KEY` is still the dev default or `< 32` chars. |
| **AUD-02** | **HIGH** | Security / Uploads | `backend/app/api/evidence.py` sanitized `/api/uploads/{filename}` using string `.replace("..", "")`, weaker than canonical path boundary checks. | **FIXED** — Replaced with `Path(filename).name` + `.resolve().is_relative_to(base_dir)`. |
| **AUD-03** | **HIGH** | Cloud Storage / AI | When `STORAGE_BACKEND=cloudinary`, `EvidenceFile.storage_path` stores a Cloudinary `public_id` rather than a local disk path, causing `run_verification_pipeline` and `/compare` to raise `FileNotFoundError`. | **FIXED** — Added `resolve_evidence_local_path()` in `utils/file_validation.py` and wired it into `api/verification.py`. |
| **AUD-04** | **HIGH** | API / SQLAlchemy | `GET /api/interventions?sort_by=...` used `getattr(Intervention, sort_by)`, allowing relationship names (e.g., `sort_by=location`) to trigger SQLAlchemy `500` errors. | **FIXED** — Added explicit `ALLOWED_SORT_COLUMNS` whitelist in `api/interventions.py`. |
| **AUD-05** | **HIGH** | CV / Comparison | `comparison_service.py` computed ORB keypoint match ratio without actually warping perspective differences via RANSAC homography before SSIM; `vision_service.py` blended detection/heuristic terminology. | **FIXED** — Implemented `cv2.findHomography(..., cv2.RANSAC)` + `cv2.warpPerspective()` in `comparison_service.py`; separated ML detection vs. OpenCV heuristic localization vs. condition estimation in `vision_service.py`. |
| **AUD-06** | **MEDIUM** | RBAC / Audit | `PUT /api/interventions/{id}` allowed `maintenance` role to alter baseline hazard/GPS; `PATCH /api/alerts/{id}` didn't validate `assigned_to_id` or log `maintenance_assigned` separately from generic updates. | **FIXED** — Restricted `maintenance` from mutating `location`/`identified_hazard`/`expected_outcome`; validated `assigned_to_id`; added explicit `intervention_status_changed` & `maintenance_assigned` audit actions. |
| **AUD-07** | **MEDIUM** | Security / JWT | `get_current_user` cast `int(payload["sub"])` without error handling, risking HTTP `500` on malformed subject claims. | **FIXED** — Wrapped `int(user_id)` in `try/except (TypeError, ValueError)` returning `401`. |
| **AUD-08** | **MEDIUM** | Frontend Error & UX | `MapPage.tsx` had unused import `Filter`; `MapPage`, `InspectionsPage`, `AlertsPage`, `ReportsPage`, and `VerificationPage` lacked explicit `isError` UI banners; `VerificationPage` lacked historical evidence frame selectors. | **FIXED** — Removed unused import, added explicit error banners across all pages, added historical before/after frame dropdowns in `VerificationPage.tsx`, and added speed-evaluation confounder notes in `AnalyticsPage.tsx`. |
| **AUD-09** | **MEDIUM** | Test Hygiene | `backend/tests/conftest.py` wrote test uploads (`INT-013_*`) into real `backend/uploads/`. | **FIXED** — Isolated `UPLOAD_DIR` to `tempfile.mkdtemp()` in `conftest.py` and removed leftover test files. |
| **AUD-10** | **LOW** | Frontend Bundle | Vite production bundle (`dist/assets/index-*.js`) is ~1.23 MB due to Recharts + Leaflet + Framer Motion in one chunk. | **OPEN (Non-blocking)** — Works cleanly; route-level `React.lazy()` code-splitting recommended for production optimization. |
| **AUD-11** | **LOW** | ML Weights | `ai/models/yolov8n.pt` and custom IRC-67 Indian road weights are not bundled in Git, so local inference relies on OpenCV heuristics until weights are supplied. | **OPEN (Documented)** — Explicitly surfaced in API/UI uncertainty flags and `ai/EVALUATION_REPORT.md`. |

---

## Verification Matrix After Fixes

- **Backend & AI Tests (`python -m pytest -v`):** 15/15 passed.
- **Alembic Migration (`alembic upgrade head`):** Verified clean schema creation on fresh SQLite database.
- **Frontend Tests (`npm test`):** 2 files, 6/6 passed.
- **Production Build (`npm run build`):** `tsc -b && vite build` passed with zero errors.
- **AI Benchmark (`python ai/evaluation.py`):** Executed across 64 controlled scenarios (see `ai/EVALUATION_REPORT.md`).
