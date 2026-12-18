# FIXTRACE

### AI-Powered Road Safety Intervention Verification & Monitoring Platform

> *"Don't just fix the road. Verify the fix. Monitor the change. Measure the impact."*

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](backend/requirements.txt)
[![React 18](https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript-61DAFB?logo=react&logoColor=000)](frontend/package.json)
[![Computer Vision](https://img.shields.io/badge/CV-OpenCV%20%2B%20YOLO%20(Optional)-5C3EE8?logo=opencv&logoColor=white)](docs/AI_PIPELINE.md)
[![CI](https://img.shields.io/github/actions/workflow/status/Nitesh0517/fixtrace-ai/ci.yml?label=CI)](.github/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-35D6C5.svg)](LICENSE)

**FIXTRACE** is an open-source, evidence-driven road safety intervention lifecycle and verification platform developed for the **IIT Madras Road Safety Hackathon 2027** under the theme **"Safer Speeds on Rural Roads and Highways"** (with secondary applications for pedestrian crossings). Rather than predicting crash risk alone, FIXTRACE provides a centralized digital record from hazard registration and engineering intervention to post-implementation visual verification, deterioration monitoring, speed effectiveness analytics, and accountability reporting.

**Project Status:** Prototype & Supervised Pilot Ready (`DEMO_MODE=false` default empty production startup + optional `DEMO_MODE=true` seeded hackathon scenarios). Model inference on real Indian highways remains **unvalidated** until supervised field datasets are collected and trained.

---

## 2. Project Overview

Road safety agencies routinely identify high-risk corridors and commission countermeasures—speed-limit signs, chevron boards, rumble strips, thermoplastic road markings, crash barriers, streetlights, and pedestrian crossings. While existing engineering and asset workflows track construction works across departments, maintaining a unified, evidence-linked post-implementation accountability record across field verification, long-term physical deterioration, maintenance escalation, and before/after speed measurement remains challenging.

**FIXTRACE** addresses this lifecycle accountability gap by connecting every registered hazard location to:

1. **Original Problem Documentation** — GPS coordinates, road category, hazard severity, and baseline photographs.
2. **Intervention Registry** — Countermeasure specification, responsible authority, target dates, and expected outcomes.
3. **AI-Assisted Visual Verification** — Multi-frame before/after evidence comparison, condition estimation, explicit uncertainty warnings, and mandatory human sign-off.
4. **Condition Monitoring & Maintenance Alerts** — Subsequent inspection logs, ORB/SSIM comparison diagnostics, and alert escalation for damaged or missing infrastructure.
5. **Speed & Safety Analytics** — Before/after mean speed, median speed, 85th percentile speed, and speed-violation rate tracking with explicit data provenance tags.
6. **Audit-Ready Reporting & AI Decision Support** — Downloadable ReportLab PDF dossiers and an SQL-grounded Copilot with strict role-based boundaries.

---

## 3. Key Features

### Implemented (Verified in Codebase & Automated Tests)
- **Geospatial Location & Intervention Registry** (`frontend/src/pages/InterventionsPage.tsx`, `MapPage.tsx`): Full CRUD lifecycle, OpenStreetMap + Leaflet corridor visualization, severity/status/category filters, and spatial clustering.
- **Evidence Security & Immutability** (`backend/app/api/evidence.py`, `backend/app/utils/`): JPEG/PNG magic-byte & MIME validation, automatic EXIF metadata stripping from stored files, SHA-256 checksums, and preserved historical before/after/inspection frames.
- **AI-Assisted Verification & Before/After Engine** (`backend/app/services/`): Local OpenCV heuristic inspector + optional Ultralytics YOLO + optional Gemini Vision multimodal summary, paired with ORB + RANSAC homography alignment and SSIM diagnostics (`VerificationPage.tsx`, `BeforeAfterSlider.tsx`).
- **Inspection & Maintenance Alert Workflow** (`InspectionsPage.tsx`, `AlertsPage.tsx`): Follow-up inspection tracking, overdue schedules, deteriorated infrastructure alerts, and human maintenance assignment/resolution.
- **Speed & Program Analytics** (`AnalyticsPage.tsx`, `PilotDashboardPage.tsx`): Category distribution, verification outcomes, inspection completion rate, mean/median/85th percentile speed analysis, and `MEASURED` / `DEMO DATA` / `ESTIMATED` / `UNAVAILABLE` provenance tags.
- **AI Decision Support Copilot** (`CopilotPage.tsx`, `backend/app/services/copilot_service.py`): Natural-language SQL-grounded query engine, 0–100 explainable maintenance priority scoring, site evidence summarization, and 9-section PDF brief export.
- **Accountability PDF Dossiers** (`ReportsPage.tsx`, `backend/app/services/report_service.py`): Single-intervention and authority-portfolio ReportLab PDF exports with limitations and provenance disclosures.
- **Production vs. Demo Mode & RBAC** (`ADMIN`, `AUTHORITY`, `INSPECTOR`, `MAINTENANCE`, `EVALUATOR`): Clean `DEMO_MODE=false` empty startup with first-run Admin bootstrap, plus `ActivityLog` audit trail.

### Partially Implemented / Requiring Field Validation
- **Custom Indian Road Vision Weights:** Dataset ingestion, validation, YAML config, and `ai/train.py` YOLO training scaffold are complete, **but custom Indian road weights (`CUSTOM_INDIAN_MODEL_PATH`) have not yet been trained or validated on real Indian highways**.
- **PostgreSQL + PostGIS Production Deployment:** Configured in SQLAlchemy/GeoAlchemy2 and `docker-compose.yml`, while local test execution uses SQLite.
- **Longitudinal Empirical Bayes Speed Evaluation:** Stores before/after telemetry, while causal impact estimation requires matched control sites over extended pilot windows.

### Planned Scope
- Fine-tuning YOLOv8/YOLOv11 weights on licensed IDD/MTSD + Indian field images; mobile offline inspection capture; institutional agency ticketing integrations (see [docs/ROADMAP.md](docs/ROADMAP.md)).

---

## 4. Application Screenshots

All screenshots below were captured directly from the live FIXTRACE web interface (`DEMO_MODE=true` demonstration dataset) and stored in `docs/screenshots/`.

### Intelligence Overview & Geospatial Map
| Mission Control Dashboard | Geospatial Intelligence Map |
| :---: | :---: |
| ![FIXTRACE Intelligence Dashboard](docs/screenshots/dashboard.png) | ![FIXTRACE Geospatial Map](docs/screenshots/map.png) |

### Intervention Lifecycle & AI Verification Center
| Intervention Registry | AI Verification Center |
| :---: | :---: |
| ![FIXTRACE Intervention Registry](docs/screenshots/interventions.png) | ![FIXTRACE AI Verification Center](docs/screenshots/ai-verification.png) |

### Evidence Comparison & Field Inspections
| Before & After Evidence Comparison | Condition Inspection Workflow |
| :---: | :---: |
| ![FIXTRACE Before and After Comparison](docs/screenshots/evidence-comparison.png) | ![FIXTRACE Inspections Page](docs/screenshots/inspections.png) |

### Analytics, Maintenance Alerts, Reporting & Copilot
| Program & Speed Analytics | Maintenance Alert Queue |
| :---: | :---: |
| ![FIXTRACE Analytics](docs/screenshots/analytics.png) | ![FIXTRACE Maintenance Alerts](docs/screenshots/maintenance-alerts.png) |

| Accountability PDF Reports | AI Decision Support Copilot |
| :---: | :---: |
| ![FIXTRACE Reports](docs/screenshots/reports.png) | ![FIXTRACE AI Copilot](docs/screenshots/ai-copilot.png) |

---

## 5. System Architecture

FIXTRACE separates the React Mission Control client from a FastAPI REST API, an immutable evidence/CV pipeline, an SQL-grounded Copilot service, and a relational/geospatial database (`SQLite` in development, `PostgreSQL + PostGIS` via Docker/production).

```mermaid
flowchart LR
    User["Authority / Inspector /<br/>Maintenance / Evaluator"] --> UI["React 18 + Vite + TypeScript<br/>(Tailwind CSS, Leaflet, Recharts)"]
    UI -->|REST API + JWT Bearer| API["FastAPI Backend<br/>(RBAC, Pydantic v2, Rate Limit)"]

    subgraph Services["Backend Services"]
        REG["Location, Intervention &<br/>Inspection Registry"]
        SEC["Evidence Ingestion<br/>(MIME/Magic Bytes, EXIF Strip, SHA-256)"]
        CV["AI Verification & Alignment<br/>(OpenCV + Optional YOLO + ORB/SSIM)"]
        COP["AI Copilot Service<br/>(SQL Grounding + Optional Gemini)"]
        PDF["ReportLab PDF Engine"]
    end

    API --> REG
    API --> SEC
    API --> CV
    API --> COP
    API --> PDF

    REG --> DB[("SQLite (Dev) /<br/>PostgreSQL + PostGIS (Prod)")]
    SEC --> FS[("Local uploads/ or<br/>Cloudinary Storage")]
    CV --> FS
    COP --> DB
    PDF --> DB
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/database-schema.md](docs/database-schema.md) for architectural and schema details.

---

## 6. Technology Stack

| Layer | Technology (Exact Repo Packages) | Usage in FIXTRACE |
|---|---|---|
| **Frontend UI** | `react` 18.3, `vite` 6, `typescript` ~5.6, `tailwindcss` 3.4, `framer-motion` 11.15, `lucide-react` | Code-split dark command UI, accessible components, animated route transitions |
| **Routing & State** | `react-router-dom` 7.1, `@tanstack/react-query` 5.62, `react-hook-form` 7.54, `zod` 3.24 | Client routing, API query caching, typed form validation |
| **Maps & Charts** | `leaflet` 1.9, `react-leaflet` 4.2, `recharts` 2.15 | OpenStreetMap interactive corridor markers, clustering, and Recharts telemetry plots |
| **Backend API** | `fastapi` 0.115, `uvicorn`, `pydantic` 2.10, `sqlalchemy` 2.0, `alembic` 1.14 | Typed REST endpoints, ORM persistence, schema migrations |
| **Auth & Security** | `PyJWT` 2.10, `bcrypt` 4.2, `python-multipart` | `HS256` JWT sessions, hashed passwords, RBAC enforcement, rate limiting |
| **Computer Vision** | `opencv-python-headless` 4.10, `ultralytics` 8.3 (optional), `pillow` 11.1, `numpy` 2.1 | Heuristic asset inspection, optional YOLO detection, ORB homography, SSIM |
| **Reporting & Database** | `reportlab` 4.2, `psycopg2-binary` 2.9, `geoalchemy2` 0.16, `cloudinary` 1.41 | Downloadable PDF dossiers, PostgreSQL/PostGIS & Cloudinary production support |
| **Testing** | `pytest` 8.3, `httpx`, `vitest` 2.1, `@playwright/test` 1.66 | Backend API/AI unit integration, frontend component tests, browser E2E suite |

---

## 7. Project Structure

```text
Road/
├── .github/workflows/ci.yml        # GitHub Actions CI (Pytest + Vitest + Vite build)
├── docker-compose.yml              # PostGIS + FastAPI + Nginx multi-container setup
├── LICENSE                         # MIT License (Copyright 2026 Nitesh Kumar Barnwal)
├── README.md                       # Root project documentation
├── ai/
│   ├── config.yaml                 # YOLO training & class configuration
│   ├── evaluation.py               # Controlled CV benchmark & stress evaluator
│   ├── EVALUATION_REPORT.md        # Synthetic benchmark report & caveats
│   ├── REAL_WORLD_VALIDATION_PLAN.md
│   ├── train.py                    # Ultralytics YOLO fine-tuning entry point
│   ├── dataset/                    # prepare_dataset.py, validate_annotations.py, analyze_dataset.py
│   ├── models/                     # Model documentation (weights excluded from git)
│   └── scripts/inspect_local.py    # Local CLI inspection helper
├── backend/
│   ├── .env.example                # Safe backend environment template
│   ├── requirements.txt            # Pinned Python dependencies
│   ├── app/
│   │   ├── main.py                 # FastAPI app, routers, CORS, rate limit middleware
│   │   ├── seed_demo.py            # Synthetic demo generator (runs only when DEMO_MODE=true)
│   │   ├── api/                    # alerts, analytics, auth, copilot, evidence, inspections, interventions, reports, users, verification
│   │   ├── core/                   # config.py, database.py, security.py
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   ├── schemas/                # Pydantic request/response contracts
│   │   ├── services/               # ai_service, vision_service, comparison_service, copilot_service, report_service, alert_service, geospatial_service
│   │   └── utils/                  # file_validation.py, image_processing.py
│   └── tests/                      # 26 Pytest unit & integration tests
├── demo/
│   ├── START_DEMO.md               # Demo mode launch & reset instructions
│   ├── HACKATHON_DEMO_GUIDE.md     # Scenario A/B/C walkthrough
│   ├── VIDEO_SCRIPT.md             # 2-minute presentation guide
│   ├── reset_demo.py               # Repeatable demo reset script
│   └── sample-data/                # Synthetic road inspection images & JSON fixtures
├── docs/
│   ├── screenshots/                # Live UI screenshots (PNG)
│   ├── PROJECT_OVERVIEW.md
│   ├── ARCHITECTURE.md
│   ├── INSTALLATION_GUIDE.md
│   ├── AI_PIPELINE.md
│   ├── API_REFERENCE.md
│   ├── TESTING_GUIDE.md
│   ├── RESPONSIBLE_AI.md
│   ├── ROADMAP.md
│   └── ...                         # Pilot governance, security audit, E2E & dataset reports
└── frontend/
    ├── .env.example                # Safe frontend environment template
    ├── package.json                # React/Vite dependencies & scripts
    ├── playwright.config.ts        # Browser E2E runner configuration
    ├── vite.config.ts              # Dev proxy (/api -> :8000) & manual vendor chunks
    ├── e2e/                        # Playwright E2E workflows
    └── src/
        ├── App.tsx                 # Lazy-loaded routes
        ├── components/             # BeforeAfterSlider, InterventionLifecycle, StatusBadge, ui/*
        ├── contexts/               # AuthContext, ToastContext
        ├── layouts/                # DashboardLayout
        ├── pages/                  # Landing, Login, Dashboard, Map, Interventions, Verification, Inspections, Alerts, Analytics, Pilot, Copilot, Reports, Admin
        └── services/api.ts         # Axios client & error helpers
```

---

## 8. Installation and Setup

Detailed instructions—including Docker Compose setup—are available in [docs/INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md).

### Quick Local Setup

#### 1. Backend (FastAPI on `127.0.0.1:8000`)

**Windows (PowerShell):**
```powershell
git clone https://github.com/Nitesh0517/fixtrace-ai.git
cd fixtrace-ai\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Linux / macOS (Bash):**
```bash
git clone https://github.com/Nitesh0517/fixtrace-ai.git
cd fixtrace-ai/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Backend API:** `http://127.0.0.1:8000`
- **Interactive Swagger UI:** `http://127.0.0.1:8000/docs`

#### 2. Frontend (React + Vite on `localhost:5173`)

**Windows (PowerShell) / Linux / macOS:**
```bash
cd frontend
npm install
cp .env.example .env   # On PowerShell: Copy-Item .env.example .env
npm run dev
```

- **Frontend Application:** `http://localhost:5173`

---

## 9. Environment Variables

Safe templates are committed as [`backend/.env.example`](backend/.env.example) and [`frontend/.env.example`](frontend/.env.example). Real `.env` files, database files, and credentials are excluded via `.gitignore`.

| File | Variable | Purpose | Default / Example |
|---|---|---|---|
| `backend/.env` | `ENVIRONMENT` | Enforces production `SECRET_KEY` length (>=32 chars) when `production` | `development` |
| `backend/.env` | `DEMO_MODE` | Controls synthetic demo seeding (`true` vs clean `false`) | `false` |
| `backend/.env` | `DATABASE_URL` | SQLite dev URL or PostgreSQL/PostGIS DSN | `sqlite:///./fixtrace.db` |
| `backend/.env` | `SECRET_KEY` | JWT signing secret (override before deployment) | dev placeholder in `.env.example` |
| `backend/.env` | `CORS_ORIGINS` | Comma-separated allowed frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `backend/.env` | `STORAGE_BACKEND` | `local` (`UPLOAD_DIR`) or `cloudinary` | `local` |
| `backend/.env` | `ENABLE_YOLO` | Enables optional Ultralytics YOLO weights alongside OpenCV | `true` |
| `backend/.env` | `YOLO_MODEL_PATH` | Path to pretrained Ultralytics checkpoint | `../ai/models/yolov8n.pt` |
| `backend/.env` | `CUSTOM_INDIAN_MODEL_PATH` | Optional future fine-tuned Indian road checkpoint | `../ai/models/fixtrace_india_roads.pt` |
| `backend/.env` | `GEMINI_API_KEY` | Optional Gemini key for multimodal CV & Copilot phrasing (never exposed to frontend) | empty (standalone local fallback) |
| `frontend/.env` | `VITE_API_URL` | Deployed FastAPI base URL (leave blank in dev to use Vite proxy) | empty |
| `frontend/.env` | `VITE_PROXY_TARGET` | Local Vite dev proxy target for `/api` requests | `http://127.0.0.1:8000` |

---

## 10. Demo Mode vs. Production Mode

| Aspect | Production Mode (`DEMO_MODE=false`, Default) | Demo Mode (`DEMO_MODE=true`) |
|---|---|---|
| **Startup Data** | Empty operational database; no synthetic locations, speeds, or alerts seeded. | Seeds 12 sample interventions (`INT-001`–`INT-012`), scenarios, and demo accounts. |
| **Account Onboarding** | First-run Admin account created cleanly through the UI at `/login`. | Demo role accounts pre-populated (documented only in [demo/START_DEMO.md](demo/START_DEMO.md)). |
| **Data Badges** | Only genuine operator entries and `MEASURED` telemetry display. | Synthetic entries carry `DEMO DATA` badges and `is_demo=true` flags. |
| **Admin Demo Controls** | `POST /api/admin/demo/reset` blocked unless `DEMO_MODE=true`. | Admins can reset or clear synthetic data cleanly. |

---

## 11. AI Pipeline and Responsible AI

FIXTRACE combines upload hardening, EXIF scrubbing, image quality diagnostics (blur/brightness), multi-stage asset inspection (`OpenCV-Road-Heuristic-Inspector v1.1.0`, optional COCO YOLO, optional custom weights, optional Gemini Vision), and **ORB + RANSAC homography alignment + SSIM** comparison (`docs/AI_PIPELINE.md`).

**Responsible AI & Scientific Boundaries** ([docs/RESPONSIBLE_AI.md](docs/RESPONSIBLE_AI.md)):
- Visual detection **does not guarantee road safety, engineering functionality, or IRC code compliance**.
- Heuristic match scores are **not** real-world accuracy rates; low brightness, blur, occlusion, and unvalidated weights escalate to `HUMAN REVIEW REQUIRED`.
- No fake or inferred accident-reduction percentages are generated; before/after speed deltas clearly disclose confounders and provenance (`MEASURED` vs `DEMO DATA` vs `ESTIMATED` vs `UNAVAILABLE`).

---

## 12. API Documentation

Run the backend and open **`http://127.0.0.1:8000/docs`** for full interactive OpenAPI documentation, or browse the complete endpoint catalog in **[docs/API_REFERENCE.md](docs/API_REFERENCE.md)**:

- **Auth:** `/api/auth/register`, `/api/auth/login`, `/api/auth/me`
- **Locations & Interventions:** `/api/locations`, `/api/interventions`
- **Evidence & AI Verification:** `/api/evidence/upload`, `/api/verification/analyze`, `/api/verification/compare`, `/api/verification/{id}/review`, `/api/verification/model-status`
- **Inspections & Alerts:** `/api/inspections`, `/api/alerts`
- **Analytics & Pilot:** `/api/analytics/dashboard`, `/api/analytics/effectiveness`, `/api/analytics/pilot`
- **AI Decision Copilot:** `/api/copilot/query`, `/api/copilot/summarize`, `/api/copilot/priorities`, `/api/copilot/report/{id}/pdf`, `/api/copilot/actions/escalate`
- **Reports & Admin:** `/api/reports/export/{id}`, `/api/reports/export-summary`, `/api/users`, `/api/activity-logs`

---

## 13. Testing and Evaluation

Latest verified suite executions on the current codebase ([docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md)):

| Suite | Command | Latest Observed Result | Notes |
|---|---|---|---|
| **Backend API, RBAC, AI & Copilot** | `backend\.venv\Scripts\python.exe -m pytest -v` | **26 passed, 0 failed** (`30.09s`) | Runs with isolated SQLite (`ENVIRONMENT=test`, `ENABLE_YOLO=false`) |
| **Frontend Unit Tests (Vitest)** | `cd frontend && npm test` | **2 files, 10 passed** (`9.67s`) | Landing, Dashboard, Copilot, Verification & Intervention tests |
| **Production Build (`tsc -b && vite build`)** | `cd frontend && npm run build` | **Passed** (`16.66s`) | Main entry bundle `91.61 kB` (`31.42 kB` gzip) |
| **Offline Synthetic CV Benchmark** | `python ai/evaluation.py` | **Precision 0.8235, Recall 0.8000, F1 0.8116** | **64 controlled synthetic images only** — NOT real highway accuracy (`ai/EVALUATION_REPORT.md`) |

Playwright browser E2E scenarios (`frontend/e2e/`) cover empty-DB startup, the 12-step full lifecycle, and 5 responsive viewports (see `docs/E2E_TEST_REPORT.md`).

---

## 14. Security and Data Privacy

- **Authentication & RBAC:** `bcrypt` password hashing, `PyJWT` (`HS256`) tokens, and strict server-side role enforcement across `ADMIN`, `AUTHORITY`, `INSPECTOR`, `MAINTENANCE`, and `EVALUATOR`.
- **Upload Validation & EXIF Stripping:** Files undergo extension, MIME, magic-byte header, and size checks (`10 MB` max); images are re-encoded cleanly with EXIF stripped to protect uploader privacy while tagging client EXIF GPS as self-reported rather than tamper-proof.
- **Secret Management & Auditability:** Production rejects weak/default `SECRET_KEY` values (`< 32` chars); Gemini keys remain backend-only; key state transitions are recorded in `ActivityLog` (`docs/SECURITY_AUDIT.md`, `docs/DATA_GOVERNANCE.md`).

---

## 15. Limitations and Future Roadmap

- **Visual-Only Scope:** Computer vision cannot measure sign retroreflectivity, structural barrier anchoring, or driver speed compliance.
- **Unvalidated Real-World Detection:** Model accuracy on diverse Indian rural corridors and weather conditions remains to be established using real annotated datasets (IDD, MTSD, field audits).
- **Planned Milestones:** Custom Indian highway model training, supervised field pilot execution ([docs/FIELD_PILOT_PLAN.md](docs/FIELD_PILOT_PLAN.md)), matched-control speed evaluation, and external PWD/road-registry interoperability ([docs/ROADMAP.md](docs/ROADMAP.md)).

---

## 16. Hackathon Context

FIXTRACE aligns directly with **"Safer Speeds on Rural Roads and Highways"** (IIT Madras Road Safety Hackathon 2027), supporting lifecycle accountability for speed-calming infrastructure—speed-limit signs, rumble strips, chevron warning signs, road markings, crash barriers, streetlights, and secondary pedestrian crossings—alongside structured speed-observation logging (mean, median, 85th percentile, violation rates).

---

## 17. Contribution Guidelines

1. Fork this repository and create a feature branch (`git checkout -b feat/your-feature`).
2. Keep `.env` files, database binaries, and large model weights out of Git commits.
3. Run backend tests (`pytest -v`) and frontend checks (`npm test && npm run build`).
4. Open a pull request describing your change, verification results, and any AI/data limitations.

---

## 18. License

Licensed under the **MIT License** — see [LICENSE](LICENSE) (`Copyright (c) 2026 Nitesh Kumar Barnwal`).

---

## 19. Contact and Acknowledgements

- **Author / Maintainer:** Nitesh Kumar Barnwal
- **Hackathon Context:** Built for the **IIT Madras Road Safety Hackathon 2027**
- **Built With:** OpenCV, Ultralytics, FastAPI, SQLAlchemy, React, Tailwind CSS, Leaflet / OpenStreetMap, Recharts, and ReportLab.
