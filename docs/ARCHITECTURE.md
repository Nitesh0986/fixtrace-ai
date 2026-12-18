# FIXTRACE — System Architecture

FIXTRACE is organized as a modular three-tier web platform separating the React geospatial command-center UI, the FastAPI application & AI pipeline backend, and the relational/geospatial persistence layer.

---

## 1. High-Level Request & Data Flow

```mermaid
flowchart LR
    User["Road Authority / Inspector / Evaluator"] --> UI["React 18 + Vite + TypeScript UI<br/>(Tailwind CSS, Leaflet, Recharts)"]
    UI -->|HTTPS / JWT Bearer + Vite /api proxy| API["FastAPI REST API<br/>(RBAC, Pydantic, Rate Limiter)"]

    subgraph BackendServices["Backend Domain & AI Services"]
        CRUD["Locations, Interventions,<br/>Inspections & Alerts"]
        EV["Evidence Security Pipeline<br/>(MIME, Magic Bytes, EXIF Strip, SHA-256)"]
        CV["CV Verification & Comparison<br/>(OpenCV + Optional YOLO + ORB/SSIM)"]
        COP["AI Copilot Engine<br/>(SQL Grounding + Optional Gemini API)"]
        RPT["ReportLab PDF Generator"]
    end

    API --> CRUD
    API --> EV
    API --> CV
    API --> COP
    API --> RPT

    CRUD --> DB[("SQLite (Dev) /<br/>PostgreSQL + PostGIS (Prod)")]
    EV --> Store[("Local Disk uploads/ or<br/>Cloudinary Object Storage")]
    CV --> Store
    COP --> DB
    RPT --> DB
```

---

## 2. Architecture Layers

### 2.1 Frontend (`frontend/src/`)
- **Routing & Code Splitting:** Lazy-loaded React Router v7 routes in `App.tsx`, manual Vite vendor chunks (`vendor-charts`, `vendor-map`, `vendor-motion`, `vendor-react`) in `vite.config.ts`.
- **State & Networking:** `@tanstack/react-query` for caching and invalidation, centralized Axios client (`services/api.ts`) attaching `Authorization: Bearer <token>`, plus `AuthContext` and `ToastContext`.
- **Visualization:** Interactive OpenStreetMap + Leaflet corridor maps (`DashboardPage.tsx`, `MapPage.tsx`) with dark map styling, Recharts analytical views (`AnalyticsPage.tsx`, `PilotDashboardPage.tsx`), and interactive before/after slider (`BeforeAfterSlider.tsx`).

### 2.2 Backend (`backend/app/`)
- **API Routers (`backend/app/api/`):**
  - `auth.py` — Registration, login, current user profile (`/api/auth/*`)
  - `interventions.py` — Road locations (`/api/locations`) & interventions (`/api/interventions`)
  - `evidence.py` — Multipart evidence upload, listing, authenticated image retrieval (`/api/evidence/*`, `/api/uploads/{filename}`)
  - `verification.py` — Single-frame CV analysis, ORB/SSIM comparison, model readiness, human override review (`/api/verification/*`)
  - `inspections.py` — Condition follow-up inspections (`/api/inspections`)
  - `alerts.py` — Maintenance alert creation & lifecycle status updates (`/api/alerts`)
  - `analytics.py` — Program metrics, speed effectiveness, spatial clustering, pilot analytics (`/api/analytics/*`)
  - `copilot.py` — Natural-language SQL-grounded query, prioritization queue, evidence summary, 9-section PDF (`/api/copilot/*`)
  - `reports.py` — Intervention & authority summary JSON + ReportLab PDF downloads (`/api/reports/*`)
  - `users.py` — Admin user management, activity audit logs, explicit demo reset/clear controls
- **Security & Middleware (`backend/app/core/security.py`, `main.py`):**
  - `bcrypt` password hashing and `PyJWT` (`HS256`) bearer tokens.
  - Strict role enforcement (`ADMIN`, `AUTHORITY`, `INSPECTOR`, `MAINTENANCE`, `EVALUATOR`).
  - Rate limiting middleware (`RATE_LIMIT_REQUESTS_PER_MINUTE`) and global error envelope.

### 2.3 Database Models (`backend/app/models/`)
- `User`, `Authority`, `ActivityLog` (`user.py`)
- `RoadLocation`, `Intervention` (`intervention.py`)
- `EvidenceFile`, `AIVerification` (`evidence.py`)
- `Inspection` (`inspection.py`)
- `MaintenanceAlert` (`alert.py`)
- `EffectivenessMetric` (`effectiveness.py`)

See [docs/database-schema.md](database-schema.md) for table relationships.

### 2.4 AI & Training Workspace (`ai/`)
- Dataset tooling: `ai/dataset/prepare_dataset.py`, `validate_annotations.py`, `analyze_dataset.py`
- Training scaffold: `ai/train.py`, `ai/config.yaml`
- Evaluation benchmark: `ai/evaluation.py`, `ai/EVALUATION_REPORT.md`

---

## 3. Core Design Principles

1. **Evidence Immutability:** Historical before, after, and inspection photographs remain preserved on disk/storage with SHA-256 checksums rather than being overwritten.
2. **Human-in-the-Loop Governance:** Automated computer-vision outputs and Copilot recommendations require explicit authority sign-off; AI never auto-certifies safety or IRC compliance.
3. **Graceful Degradation:** Core workflows run locally via OpenCV heuristics and deterministic SQL Copilot synthesis even when custom YOLO weights or `GEMINI_API_KEY` are absent.
4. **Strict Data Provenance:** Measured observations, synthetic demo rows (`is_demo`), heuristic estimates, and unavailable fields are tagged distinctly in both database payloads and UI/PDF outputs.
