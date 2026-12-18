# FIXTRACE — Optional Evaluation Demo Mode Guide

## 1. Purpose

Hackathon evaluators and demonstration hosts can optionally activate `DEMO_MODE=true` to evaluate FIXTRACE with 12 pre-seeded road safety corridors (`INT-001` through `INT-012`), synthetic before/after imagery, longitudinal inspections, alerts, and clearly labelled synthetic speed telemetry.

All generated synthetic records carry `is_demo = True` (`DEMO DATA` badges in the UI and `[DEMO DATA RECORD]` headers in exported PDFs) and are never misclassified as measured field telemetry.

---

## 2. Enabling Demo Mode

1. **Via Environment Variable:**
   ```powershell
   $env:DEMO_MODE="true"
   ```
   When FastAPI starts with `DEMO_MODE=true` on a fresh database, `seed_demo_data(db)` populates the demo corridors idempotently.

2. **Via Reproducible Demo Reset Script:**
   ```powershell
   backend\.venv\Scripts\python.exe demo\reset_demo.py
   ```
   Rebuilds `backend/fixtrace.db` cleanly with Scenario A/B/C fixtures (`demo/sample-data/images/`).

3. **Via Administrator UI Control (Runtime Reset / Clear):**
   - Sign in as an **Administrator** (`role == "admin"`).
   - Navigate to **Administration (`/app/admin`)**.
   - Use **Reset Demo Dataset** (active when `DEMO_MODE=true`) or **Clear Synthetic Demo Records** (removes `is_demo=True` rows while keeping real field data).
   - Non-admin roles and Production environments (`DEMO_MODE=false`) are blocked (`HTTP 403`) on `POST /api/admin/demo/reset`.
