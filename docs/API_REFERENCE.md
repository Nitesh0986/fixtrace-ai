# FIXTRACE — REST API Reference

Base URL (local development): `http://127.0.0.1:8000`
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`
Authentication: JWT Bearer token (`Authorization: Bearer <access_token>`) returned by `/api/auth/login` or `/api/auth/register`.

---

## System

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Returns service health, environment, `demo_mode`, `needs_bootstrap`, and AI engine status (`yolo_enabled`, `gemini_enabled`). |

## Authentication (`/api/auth`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public (first-run bootstrap) / Admin | Registers initial Admin on empty DB or user account when permitted. |
| `POST` | `/api/auth/login` | Public | Authenticates email & password via `bcrypt` and returns JWT token + user profile. |
| `GET` | `/api/auth/me` | Authenticated | Returns the current authenticated user's identity and role. |

## Road Locations & Interventions

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/locations` | Authenticated | Lists registered road locations with coordinates and metadata. |
| `POST` | `/api/locations` | `ADMIN`, `AUTHORITY` | Registers a hazardous road location. |
| `GET` | `/api/interventions` | Authenticated | Lists interventions with filtering support (`status`, `category`, `search`). |
| `POST` | `/api/interventions` | `ADMIN`, `AUTHORITY` | Creates an intervention linked to a road location. |
| `GET` | `/api/interventions/{intervention_id}` | Authenticated | Retrieves intervention details. |
| `PUT` | `/api/interventions/{intervention_id}` | `ADMIN`, `AUTHORITY`, `INSPECTOR` | Updates intervention fields or lifecycle state. |
| `DELETE` | `/api/interventions/{intervention_id}` | `ADMIN`, `AUTHORITY` | Deletes an intervention record with audit trail logging. |

## Evidence Management

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/evidence/upload` | `ADMIN`, `AUTHORITY`, `INSPECTOR`, `MAINTENANCE` | Uploads JPEG/PNG road evidence (`before`, `after`, `inspection`), validates magic bytes, strips EXIF, computes SHA-256 hash. |
| `GET` | `/api/evidence` | Authenticated | Lists evidence records filtered by `intervention_id`. |
| `GET` | `/api/evidence/{evidence_id}` | Authenticated | Retrieves single evidence metadata record. |
| `GET` | `/api/uploads/{filename}` | Authenticated / Controlled | Serves sanitized stored evidence files. |

## AI Verification & Comparison (`/api/verification`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/verification/analyze` | `ADMIN`, `AUTHORITY`, `INSPECTOR` | Runs single-frame CV/YOLO/Gemini inspection and stores immutable `AIVerification` record. |
| `POST` | `/api/verification/compare` | `ADMIN`, `AUTHORITY`, `INSPECTOR` | Runs ORB + RANSAC homography alignment + SSIM comparison across before/after frames. |
| `GET` | `/api/verification/model-status` | Authenticated | Returns active model name, source, weight availability, and validation disclosure. |
| `GET` | `/api/verification/intervention/{intervention_id}` | Authenticated | Lists verification history for an intervention. |
| `GET` | `/api/verification/{verification_id}` | Authenticated | Fetches individual verification output. |
| `POST` | `/api/verification/{verification_id}/review` | `ADMIN`, `AUTHORITY` | Records authorized human verification override / sign-off decision. |

## Inspections & Maintenance Alerts

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/inspections` | Authenticated | Lists inspection records and overdue follow-ups. |
| `POST` | `/api/inspections` | `ADMIN`, `AUTHORITY`, `INSPECTOR` | Logs a field inspection and updates condition status / escalation triggers. |
| `GET` | `/api/inspections/{inspection_id}` | Authenticated | Fetches an inspection record. |
| `PUT` | `/api/inspections/{inspection_id}` | `ADMIN`, `AUTHORITY`, `INSPECTOR` | Updates an inspection entry. |
| `GET` | `/api/alerts` | Authenticated | Lists maintenance alerts filtered by status/severity. |
| `POST` | `/api/alerts` | `ADMIN`, `AUTHORITY`, `INSPECTOR`, `MAINTENANCE` | Creates a maintenance alert manually or from field findings. |
| `PATCH` | `/api/alerts/{alert_id}` | `ADMIN`, `AUTHORITY`, `MAINTENANCE` | Updates alert lifecycle (`open`, `acknowledged`, `assigned`, `resolved`) and assignee notes. |

## Analytics & Pilot Telemetry (`/api/analytics`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/analytics/dashboard` | Authenticated | Aggregated KPIs, status distributions, recent activity, and geospatial summary. |
| `GET` | `/api/analytics/interventions` | Authenticated | Category breakdown and verification distribution. |
| `GET` | `/api/analytics/effectiveness` | Authenticated | Speed and observation comparisons with explicit provenance tags (`MEASURED`, `DEMO`, `ESTIMATED`, `UNAVAILABLE`). |
| `POST` | `/api/analytics/effectiveness` | `ADMIN`, `AUTHORITY`, `INSPECTOR`, `EVALUATOR` | Submits field speed observation (mean, median, 85th percentile, speeding %, period). |
| `GET` | `/api/analytics/risk-prioritization` | Authenticated | Heuristic risk/maintenance priority ordering. |
| `GET` | `/api/analytics/clusters` | Authenticated | Spatial hotspot clustering around road coordinates. |
| `POST` | `/api/analytics/assistant` | Authenticated | Legacy structured assistant endpoint. |
| `GET` | `/api/analytics/pilot` | Authenticated | Dedicated Field Pilot KPIs, inspection compliance, and data quality indicators. |

## AI Decision Support Copilot (`/api/copilot`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/copilot/query` | Role-scoped Authenticated | Natural-language database-grounded query with SQL evidence citations and optional Gemini synthesis. |
| `POST` | `/api/copilot/summarize` | Role-scoped Authenticated | Generates site-level evidence & condition summary separated into facts vs. recommendations. |
| `GET` | `/api/copilot/priorities` | Role-scoped Authenticated | Returns 0–100 explainable maintenance & inspection prioritization queue. |
| `GET` | `/api/copilot/report/{intervention_id}` | Role-scoped Authenticated | Builds structured 9-section decision brief payload. |
| `GET` | `/api/copilot/report/{intervention_id}/pdf` | Role-scoped Authenticated | Streams downloadable 9-section Copilot brief PDF (`application/pdf`). |
| `POST` | `/api/copilot/actions/escalate` | `ADMIN`, `AUTHORITY`, `INSPECTOR` | Creates human-approved maintenance escalation alert from Copilot priority queue. |

## Accountability Reports (`/api/reports`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/reports/intervention/{intervention_id}` | Authenticated | JSON dossier for an individual intervention. |
| `GET` | `/api/reports/export/{intervention_id}` | Authenticated | Downloadable ReportLab PDF dossier for a single intervention. |
| `GET` | `/api/reports/authority-summary` | Authenticated | Portfolio-wide road authority summary metrics. |
| `GET` | `/api/reports/export-summary` | Authenticated | Downloadable portfolio PDF dossier with provenance disclosures. |

## Administration & Demo Controls

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` / `POST` / `PATCH` | `/api/users`, `/api/users/{user_id}` | `ADMIN` | User provisioning, activation toggles, and RBAC role assignment. |
| `GET` / `POST` | `/api/authorities` | Authenticated / `ADMIN` | Road authority registry management. |
| `GET` | `/api/activity-logs` | `ADMIN`, `AUTHORITY` | Immutable action audit log query. |
| `POST` | `/api/admin/demo/reset` | `ADMIN` | Explicit demo data reseed (explicitly tagged `DEMO DATA`). |
| `POST` | `/api/admin/demo/clear` | `ADMIN` | Clears synthetic `DEMO DATA` rows for clean operational use. |
