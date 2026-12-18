# FIXTRACE — Reliable Demo Startup, Reset & Troubleshooting Guide

**Zero External API Dependency:** The FIXTRACE core demonstration runs 100% locally with SQLite (`backend/fixtrace.db`), local file storage (`backend/uploads/`), and the deterministic OpenCV road-feature pipeline. If `GEMINI_API_KEY` is blank or unreachable, the backend safely falls back to local OpenCV analysis without blocking any workflow.

---

## 1. Demo Reset (Optional — Restores Clean Baseline)

Run from the repository root (`C:\Users\nites\Desktop\Road`):
```powershell
backend\.venv\Scripts\python.exe demo\reset_demo.py
```
This cleanly wipes `backend/fixtrace.db` and temporary uploads, re-seeds all 12 `DEMO DATA` interventions, 3 authorities, 5 RBAC demo users, and ensures `demo/sample-data/images/SCENARIO_C_low_light_blur.jpg` is ready.

---

## 2. Startup Instructions (2 Terminals)

### Terminal 1 — FastAPI Backend (Port 8000)
```powershell
cd C:\Users\nites\Desktop\Road\backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
Wait for `FIXTRACE API started` and verify `http://127.0.0.1:8000/api/health` returns `{"status":"healthy"}`.

### Terminal 2 — React Frontend (Port 5173)
```powershell
cd C:\Users\nites\Desktop\Road\frontend
npm run dev
```
Open `http://localhost:5173`.

---

## 3. Reproducible Demo Scenarios (All Tagged `DEMO DATA`)

Log in at `/login` using **Road Safety Authority** (`authority@fixtrace.gov.in` / `Fixtrace@2027`).

### Scenario A — Successful Intervention (`INT-009` → Verified Speed-Limit Sign)
1. Open **AI Verification** (`/app/verification`) and select **`INT-009`** (*Speed-Limit 50 Sign — Chengalpattu Bypass Merge*).
2. Select **After Photo (Run AI)** and upload `demo/sample-data/images/INT-001_after.jpg`.
3. Observe bounding-box localization, OpenCV before-after comparison (`0 -> 1` detection), `UNVALIDATED ON REAL INDIAN ROADS` transparency banner, and Responsible AI flags.
4. Enter a human review note and click **Save Human Review Decision**.

### Scenario B — Infrastructure Deterioration (`INT-001` Follow-Up Inspection → Alert)
1. Open **Inspections** (`/app/inspections`) and select **`INT-001`** (previously visually verified).
2. Set Observed Condition = `damaged`, enter `"Follow-up check found bent post after monsoon winds"`, check **Trigger Maintenance Alert Immediately**, and save.
3. Observe historical verified inspection preserved + new maintenance alert auto-generated under **Alerts** (`/app/alerts`), where **Assign Crew** can be clicked.

### Scenario C — Insufficient Evidence (Escalation Without Auto-Approval)
1. Open **AI Verification** (`/app/verification`) and select **`INT-012`** (*Pedestrian Crossing — Guduvanchery Railway Approach*).
2. Upload `demo/sample-data/images/SCENARIO_C_low_light_blur.jpg` under **After Photo (Run AI)**.
3. Observe FIXTRACE detect `low_illumination` + `motion_or_focus_blur` + `severe_occlusion_or_low_scene_contrast`, return `requires_human_inspection` with `requires_human_review = true`, and refuse automatic approval.

---

## 4. Shutdown Instructions

Press `Ctrl + C` in both Terminal 1 (Uvicorn) and Terminal 2 (Vite) to stop servers cleanly.

---

## 5. Troubleshooting

- **Port 8000 or 5173 already in use:** Run backend on another port (e.g. `--port 18000`) and launch Vite with `$env:VITE_PROXY_TARGET="http://127.0.0.1:18000"; npm run dev -- --port 15173`.
- **Leaflet map tiles appear blank:** Ensure internet access for OpenStreetMap/CartoDB dark basemaps; markers and clusters still render from the local backend even offline.
- **Database schema mismatch after pulls:** Run `python demo/reset_demo.py` or `alembic upgrade head` inside `backend/`.
