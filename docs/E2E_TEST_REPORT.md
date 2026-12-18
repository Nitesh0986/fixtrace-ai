# FIXTRACE — End-to-End Testing Report

**Test Date:** 2026-12-15  
**Test Environments:** Live FastAPI + SQLite (`uvicorn`, port `18000`) + Live Vite Dev Server (`15173`) + Headless Microsoft Edge via Playwright `1.66.0`, plus Pytest & Vitest suites.

---

## 1. Browser End-to-End Workflow (`frontend/e2e/workflow.spec.ts`)

Executed against live FastAPI + SQLite + OpenCV + ReportLab PDF + React SPA:

| Step | Action Tested in Browser | Observed Result |
| --- | --- | --- |
| 1 | Sign in via `/login` as Road Safety Authority (`authority@fixtrace.gov.in`) | Redirected to `/app/dashboard`, KPI overview visible |
| 2–3 | Open `/app/interventions`, fill Zod-validated form (location + hazard + speed intervention), submit | Created persisted intervention (`INT-013`), row rendered |
| 4 | Open Intervention Detail modal (8-stage lifecycle visible) → navigate to `/app/verification` | Navigated with `?interventionId=...` selected |
| 5 | Upload Before photograph (`INT-001_before.jpg`) & After photograph (`INT-001_after.jpg`) | Real multipart upload + OpenCV verification executed |
| 6 | Inspect 4-pillar epistemic badges & unvalidated-model warning | `Not Established by Photo Alone` & `UNVALIDATED ON REAL INDIAN ROADS` visible |
| 7 | Submit human authority review override note | Saved to audit trail (`Human verification review saved to audit trail`) |
| 8–10 | Navigate to `/app/inspections`, log `damaged` follow-up inspection | Inspection persisted & maintenance alert auto-generated |
| 11 | Navigate to `/app/alerts`, click `Assign Crew` on generated alert | Alert status updated (`Alert status updated`) |
| 12 | Navigate to `/app/reports`, select intervention, verify `/api/reports/export/{id}` | HTTP `200`, `Content-Type: application/pdf`; UI cleanup delete verified |

- **Playwright Run Summary:** **2/2 passed** in `28.7s` (12-step E2E workflow in `18.2s`; desktop `1440x900` + mobile `390x844` overflow audit across 5 routes in `7.5s`).

---

## 2. Automated Backend & Frontend Unit/Integration Suites

- **Backend & AI (`cd backend; .\.venv\Scripts\python.exe -m pytest -v`):** **18/18 passed**
- **Frontend Unit & RBAC (`cd frontend; npm test`):** **7/7 passed** (2 test files)
- **Production Build (`cd frontend; npm run build`):** `tsc -b && vite build` passed with zero errors.
