# FIXTRACE — Production Mode Deployment & Operations Guide

## 1. Clean Production Default (`DEMO_MODE=false`)

By default (`backend/app/core/config.py` and `backend/.env.example`), `DEMO_MODE` is set to `false`:
- **No synthetic data on startup:** Starting FastAPI creates database schema/columns (`Base.metadata.create_all` + `ensure_schema_columns`) cleanly with **zero** seeded interventions, **zero** sample inspections, **zero** fake speed measurements, and **zero** hardcoded demo accounts.
- **Safe First-User Onboarding:** When `GET /api/health` detects `user_count == 0` (`needs_bootstrap: true`), `LoginPage` allows registering the very first account as **Administrator** or **Road Safety Authority**. Once created, `needs_bootstrap` automatically flips to `false` and public sign-up is restricted to `inspector` and `evaluator` roles.
- **No Demo Credential Exposure:** In Production Mode, `LoginPage` displays no sample email directory and pre-fills no passwords.
- **Empty State Guidance:** Every module (`DashboardPage`, `InterventionsPage`, `AnalyticsPage`, `InspectionsPage`, `AlertsPage`) presents actionable empty states guiding users to log real locations, interventions, inspections, and speed surveys.

---

## 2. Production Configuration Checklist

Set the following in `backend/.env` or hosting environment variables:

```env
ENVIRONMENT=production
DEBUG=false
DEMO_MODE=false
SECRET_KEY=<32+ character cryptographically random hex string>
DATABASE_URL=postgresql+psycopg2://<user>:<pass>@<host>:5432/fixtrace
CORS_ORIGINS=https://your-fixtrace-domain.vercel.app
STORAGE_BACKEND=cloudinary
```

*(Optionally configure `GEMINI_API_KEY` on the backend only; leave empty to run purely with local CV + deterministic AI Copilot summaries.)*

---

## 3. Standalone Road Location & Intervention Endpoints

- `GET /api/locations` / `POST /api/locations`: Manage road locations independently (`is_demo=False`).
- `GET /api/interventions` / `POST /api/interventions`: Register interventions tied to road locations.
- `POST /api/admin/demo/clear`: Allows Administrators to purge any residual synthetic `is_demo=True` records while retaining real field entries.
