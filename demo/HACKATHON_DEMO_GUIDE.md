# FIXTRACE — IIT Madras Road Safety Hackathon 2027 Demo Guide

This guide provides a deterministic, step-by-step live demonstration script covering all three core scenarios (**Successful Intervention**, **Failed/Damaged Intervention**, and **Longitudinal Deterioration**), plus full end-to-end live creation.

---

## 1. Startup & Pre-Flight Check

1. **Start Backend** (from `backend/`):
   ```powershell
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
   Verify `http://localhost:8000/api/health` returns `{"status":"healthy"}`.
2. **Start Frontend** (from `frontend/`):
   ```powershell
   npm run dev
   ```
   Open `http://localhost:5173`.

---

## 2. Demo Login Credentials

- **URL:** `http://localhost:5173/login`
- **Password for all demo personas:** `Fixtrace@2027`
- **Authority Persona (Recommended for full walkthrough):** `authority@fixtrace.gov.in`
- **Field Inspector Persona:** `inspector@fixtrace.gov.in`
- **Maintenance Officer Persona:** `maintenance@fixtrace.gov.in`

---

## 3. Guided 5-Minute Live Demo Flow

### Step 1: Landing Page & Intelligence Dashboard
1. Start at `/` (`LandingPage`) and click through the **6-Stage Interactive Lifecycle** widget.
2. Click **Explore Intelligence Dashboard** (`/app/dashboard`).
   - Point out the **`INCLUDES 12 DEMO RECORDS`** tag, 6 live DB KPI cards, condition trend chart, transparent **Risk Prioritization** table, and test the **AI Inspection Assistant** with: `"Which interventions need immediate attention?"`.

### Step 2: Geospatial Map (`/app/map`)
1. Open **Geospatial Map** to show color-coded markers (Green = Verified, Yellow = Pending, Red = Critical/Damaged, Blue = Under Inspection) and **Hotspot Clusters**.
2. Click marker **`INT-001`** to open the side telemetry panel, then click **Open in AI Verification Center**.

### Step 3: Scenario A — Successful Intervention (`INT-009` or New Record)
- **Option 1 (Fast Demo on `INT-009`):**
  1. Go to **AI Verification** (`/app/verification`) and select **`INT-009 — Speed-Limit 50 Sign — Chengalpattu Bypass Merge`** (currently `pending_verification`, has `INT-009_before.jpg`).
  2. Select **After Photo (Run AI)** and upload `demo/sample-data/images/INT-001_after.jpg`.
  3. **Expected Output:** Pipeline runs OpenCV detection (`speed_limit_sign`, confidence ~`0.81`), updates before-after comparison (`0 -> 1` detection), sets verification status to `verified_visually`, and displays Responsible AI uncertainty note requiring human sign-off.
  4. Enter review note `"Verified 50 km/h sign placement in live demo"` and click **Save Human Review Decision**.

### Step 4: Scenario B — Failed / Damaged Verification (`INT-010` or `INT-003`)
1. Select **`INT-010 — Crash Barrier Repair — Mahabalipuram ECR Bend`** in **AI Verification**.
2. Show the draggable **Before/After Slider** comparing intact baseline vs. impact-bent guardrail (`damaged`), and review the **OpenCV Comparison Diagnostics** + **`HUMAN REVIEW REQUIRED`** badge.
3. Click **Re-Run CV Analysis** or navigate to **Alerts** (`/app/alerts`) to show the critical alert `"Impact-damaged crash barrier on ECR KM-51"`.

### Step 5: Scenario C — Longitudinal Deterioration & Maintenance Workflow
1. Navigate to **Inspections** (`/app/inspections`).
2. Select **`INT-001`** (which was previously verified visually), set Date = today, Condition = `damaged`, Notes = `"Heavy monsoon wind bent sign post during follow-up check"`, check **Trigger Maintenance Alert Immediately**, and click **Save Inspection Record**.
3. **Expected DB Changes:**
   - New inspection appended to the chronological timeline (historical verified record preserved).
   - `INT-001` status updates to `maintenance_required`.
   - New `MaintenanceAlert` created automatically.
4. Go to **Alerts** (`/app/alerts`), sign in or act as Maintenance/Authority, click **Acknowledge** → **Assign Crew** → **Resolve**.

### Step 6: Safer Speeds Analytics & PDF Dossier
1. Open **Analytics** (`/app/analytics`) to show paired before/after **Average Speed**, **85th Percentile Speed**, and **Violation Rate** for `INT-001`, `INT-002`, and `INT-004` (`DEMO DATA`) alongside `INT-012` (`UNAVAILABLE`), plus the methodological confounders panel.
2. Open **Reports** (`/app/reports`), select **`INT-001`**, and click **Export PDF Report** to download `FIXTRACE_Report_INT-001.pdf` containing embedded before/after images, AI results, inspection history, speed metrics, and next action.

---

## 4. Recovery Instructions (If Demo State Needs Reset)

If you want to reset the database back to the clean 12-record baseline before another presentation:
```powershell
# Stop uvicorn, delete local SQLite DB, and restart uvicorn
Remove-Item -Force backend\fixtrace.db -ErrorAction SilentlyContinue
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
FastAPI's `lifespan` hook will automatically recreate all 10 tables and re-seed the clean 12 demo scenarios.
