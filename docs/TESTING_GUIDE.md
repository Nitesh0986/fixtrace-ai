# FIXTRACE — Testing & Verification Guide

All verification suites run locally with deterministic in-memory SQLite test isolation (`ENVIRONMENT=test`) and zero dependency on external cloud APIs.

---

## 1. Backend Test Suite (Pytest)

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Latest verified test coverage across `backend/tests/`:
- `test_ai_pipeline.py` (10 tests): Vision detection paths, comparison alignment, confidence/uncertainty flags, Responsible AI escalation rules.
- `test_api_and_ai.py` (5 tests): Authentication, RBAC enforcement, CRUD persistence, evidence uploads, verification review, PDF export.
- `test_copilot.py` (5 tests): SQL-grounded queries, RBAC scoping, Gemini failure fallback, explainable prioritization, 9-section Copilot PDF output.
- `test_dataset_and_ai_integration.py` (3 tests): Missing model weights fallback, invalid file upload rejection, dataset annotation validation & metadata serialization.
- `test_pilot_and_governance.py` (2 tests): Field inspection workflows, speed observation provenance (`MEASURED`), pilot metrics, maintenance escalation.
- `test_production_mode.py` (1 test): Clean `DEMO_MODE=false` empty-database startup and admin bootstrap verification.

---

## 2. Frontend Unit Tests & Production Build

```powershell
cd frontend
npm test
npm run build
```

- `npm test` runs **Vitest** (`App.test.tsx`, `VerificationUpload.test.tsx`, 10 test cases total).
- `npm run build` executes TypeScript verification (`tsc -b`) and generates code-split production bundles in `frontend/dist/`.

---

## 3. Browser End-to-End Tests (Playwright)

Ensure Playwright browsers (or Chromium/Edge channel configured in `frontend/playwright.config.ts`) are installed, then run:

```powershell
cd frontend
npm run test:e2e
```

Verified E2E scenarios in `frontend/e2e/`:
- Clean empty-state startup under `DEMO_MODE=false`, admin bootstrap, and end-to-end 12-step operational workflow (location registration -> intervention creation -> evidence upload -> AI verification -> human review -> inspection -> deterioration alert -> speed analytics -> PDF report).
- Multi-viewport responsive checks (`1440x900`, `1280x800`, `1024x768`, `768x1024`, `390x844`).

---

## 4. Offline AI Evaluation Benchmark

```powershell
python ai/evaluation.py
```

Generates precision, recall, F1-score, confusion matrix, FPR/FNR, and adverse lighting/blur/occlusion escalation metrics against a controlled 64-image synthetic benchmark (`ai/EVALUATION_REPORT.md`).

---

## 5. Continuous Integration

GitHub Actions workflow [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs `python -m pytest -v`, `npm test`, and `npm run build` automatically on pushes and pull requests to `main`.
