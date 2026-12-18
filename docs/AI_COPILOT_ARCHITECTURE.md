# FIXTRACE — AI Copilot Architecture

## 1. Overview

The FIXTRACE AI Copilot transforms historical road intervention records, field inspection logs, photographic evidence provenance, maintenance alerts, and speed telemetry into structured, human-governed decision support.

---

## 2. Architecture Flow

```
Authenticated User (JWT + Role)
       │
       ▼
POST /api/copilot/query  |  POST /api/copilot/summarize  |  GET /api/copilot/priorities
       │
       ├──► Role & RBAC Filter (admin / authority / inspector / maintenance / evaluator)
       │
       ├──► SQL Retrieval Layer (`copilot_service._load_full_context`)
       │       ├── Interventions + RoadLocation + Authority
       │       ├── Chronological Inspections + Metadata
       │       ├── EvidenceFiles (SHA-256, Image Quality) + AIVerifications
       │       ├── MaintenanceAlerts (Severity, Age, Assignee)
       │       └── EffectivenessMeasurements (Provenance, Mean/Median/85th Speed, Control Site)
       │
       ├──► Deterministic Intent & Evidence Engine
       │       ├── Extracts Verified DB Facts
       │       ├── Audits Missing Information / Telemetry Gaps
       │       └── Computes Rule-Based Priority Tier (`geospatial_service`)
       │
       └──► Optional Gemini Grounded Synthesis (`_call_gemini_grounded`)
               ├── Receives strictly serialized verified facts (zero DB hallucination prompt)
               ├── 12s HTTP timeout + 1 automatic retry
               └── Safe fallback to `deterministic_rule_engine` on missing key / error / timeout
```

---

## 3. Core Backend & Frontend Modules

- **Schemas:** `backend/app/schemas/copilot.py` (`CopilotQueryRequest`, `CopilotSummarizeRequest`, `CopilotResponse`, `CopilotDecisionReport`)
- **Service Layer:** `backend/app/services/copilot_service.py` (retrieval, 8 curated + arbitrary query classification, Gemini client with fallback, evidence summarization, 9-section JSON & PDF brief generator)
- **Priority Scoring:** `backend/app/services/geospatial_service.py` (`compute_risk_prioritization_score`)
- **API Router:** `backend/app/api/copilot.py` (registered in `backend/app/main.py`)
- **Frontend UI:** `frontend/src/pages/CopilotPage.tsx` (lazy-loaded route `/app/copilot` in `App.tsx`, top-level `"AI Copilot"` link in `DashboardLayout.tsx`)
