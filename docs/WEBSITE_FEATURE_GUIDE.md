# FIXTRACE — Live Website Features & Working Walkthrough (With Screenshots)

This document provides a complete, English-language guide to **every module, workflow, and feature currently working** on the live FIXTRACE web application, accompanied by real screenshots captured from the running system (`http://127.0.0.1:15173`).

---

## Live System Capabilities at a Glance

| Module | Route | Working Functionality Verified |
|---|---|---|
| **Public Landing Page** | `/` | Interactive 6-question lifecycle overview, architecture highlights, CTA links to `/login` and `/app/dashboard`. |
| **Authentication & RBAC** | `/login` | `bcrypt` + JWT bearer login, first-run Admin bootstrap when `DEMO_MODE=false`, 5 role scopes (`ADMIN`, `AUTHORITY`, `INSPECTOR`, `MAINTENANCE`, `EVALUATOR`). |
| **Mission Control Overview** | `/app/dashboard` | Live backend KPIs (12 locations, 12 interventions, verified/pending counts, open alerts, overdue inspections), date/location filters, OpenStreetMap dark preview, status distribution chart. |
| **Intervention Registry** | `/app/interventions` | Search, lifecycle & category filters, sorting, Create/Edit/View/Delete intervention workflows with Zod validation. |
| **AI Verification Center** | `/app/verification` | Evidence upload (JPEG/PNG, EXIF stripped, SHA-256), OpenCV heuristic analysis + optional YOLO + Gemini Vision multimodal analysis, before/after comparison slider, ORB homography + SSIM diagnostics, uncertainty warnings, human authority sign-off. |
| **Geospatial Intelligence Map** | `/app/map` | OpenStreetMap dark corridor markers color-coded by verification state, hotspot clustering overlay, severity/type/status filters, clickable site inspection panels, and "Register Road Location". |
| **Inspection Management** | `/app/inspections` | Stage 4 field inspection form (date, observed condition, weather, lighting, traffic volume, optional inspection photo, immediate maintenance trigger) and chronological evidence timeline. |
| **Program & Speed Analytics** | `/app/analytics` | Category distribution, verification outcomes, maintenance lifecycle, inspection completion charts, speed observation logging (`Log Speed / Safety Observation`), and strict data provenance tags (`DEMO DATA`, `MEASURED`, `ESTIMATED`, `UNAVAILABLE`). |
| **Pilot Monitor Dashboard** | `/app/pilot` | Field pilot KPIs, data quality indicator bars (before/after photo pairs, sharpness/lighting checks, weather/lighting metadata, human-reviewed %), speed provenance breakdown, and flagged site list. |
| **AI Decision Copilot** | `/app/copilot` | SQL-grounded natural-language querying + Gemini response synthesis, 0–100 explainable priority queue, site evidence summarizer, human-approved alert escalation, and 9-section PDF decision brief export. |
| **Maintenance Alert Center** | `/app/alerts` | Filterable alert cards (`open`, `acknowledged`, `assigned`, `resolved`), severity badges, crew assignment, resolution workflow, and direct evidence jump links. |
| **Accountability Report Center** | `/app/reports` | Single-intervention and authority-portfolio JSON views plus downloadable ReportLab PDF dossiers containing problem, evidence, AI review, inspections, and speed outcomes. |
| **Administration & Settings** | `/app/admin` | Live system health (`API Status: HEALTHY v1.0.0`, `Gemini Vision Integration: Configured & Active`), road authority registry, RBAC user creation & role editing, audit trail (`ActivityLog`), and demo record cleanup controls. |

---

## 1. Public Landing Page (`/`)

- **What works:** Introduces the hackathon problem statement, the 6 accountability questions answered for every road asset, workflow walkthrough, Responsible AI disclosures, and direct navigation to Sign In (`/login`) or the Mission Control Dashboard.

![FIXTRACE Public Landing Page](screenshots/landing-page.png)

---

## 2. Mission Control Dashboard (`/app/dashboard`)

- **What works:**
  - Queries live database KPIs (`Registered Locations`, `Total Interventions`, `Verified Implementations`, `Pending Verifications`, `Open Maintenance Alerts`, `Overdue Inspections`).
  - Supports keyword search, location selector, date range filtering, manual refresh, and quick actions (`+ Register Intervention`, `AI Verification Center`).
  - Displays interactive OpenStreetMap corridor markers and a live Intervention Status Distribution chart tagged clearly when demo records are active.

![FIXTRACE Intelligence Overview Dashboard](screenshots/dashboard.png)

---

## 3. Intervention Registry (`/app/interventions`)

- **What works:**
  - Full lifecycle CRUD for road interventions (`planned`, `in progress`, `implemented`, `under inspection`, `maintenance required`).
  - Filterable by lifecycle status, infrastructure category (`speed limit sign`, `warning sign`, `chevron sign`, `rumble strips`, `road markings`, `pedestrian crossing`, `crash barrier`, `streetlight`), and search text.
  - Role-protected edit/delete controls with confirmation dialogs and audit logging.

![FIXTRACE Intervention Registry](screenshots/interventions.png)

---

## 4. AI Verification Center & Before/After Comparison (`/app/verification`)

- **What works:**
  - **Evidence Ingestion:** Uploads Before/After photographs (JPEG/PNG up to 10 MB), validates magic bytes, strips EXIF metadata for privacy, computes SHA-256 digests, and preserves historical frames without overwriting prior uploads.
  - **Computer Vision Engine:** Runs `OpenCV-Road-Heuristic-Inspector v1.1.0` + optional YOLO + configured **Gemini Vision** multimodal analysis (`gemini-2.5-flash`).
  - **Before & After Slider + Diagnostics:** Interactive drag slider (`BeforeAfterSlider`) with zoom controls, **ORB + RANSAC homography alignment** inlier counts, and **SSIM** similarity metrics.
  - **Responsible AI & Human Sign-Off:** Separates implementation detection, condition estimate, functionality ("Not Established by Photo Alone"), and safety effectiveness ("Not Established"). Displays explicit uncertainty warnings (`unvalidated model version not field verified`, low quality, missing objects) and lets an authorized `AUTHORITY` or `ADMIN` record a human review decision.

| AI Verification Overview | Before/After Comparison & Human Review |
| :---: | :---: |
| ![FIXTRACE AI Verification Center](screenshots/ai-verification.png) | ![FIXTRACE Evidence Comparison](screenshots/evidence-comparison.png) |

---

## 5. Geospatial Intelligence Map (`/app/map`)

- **What works:**
  - Interactive Leaflet + dark-styled OpenStreetMap map displaying color-coded markers (`Verified Visually`, `Pending Verification`, `Critical / Damaged`, `Under Inspection`, `Standalone Location`).
  - Toggleable **Hotspot Clusters** overlay circles highlighting high-density critical/maintenance zones.
  - Live filters for location search, intervention type, severity, and verification status, plus **+ Register Road Location** modal and marker detail inspection drawer.

![FIXTRACE Geospatial Intelligence Map](screenshots/map.png)

---

## 6. Inspection Management & History (`/app/inspections`)

- **What works:**
  - Stage 4 longitudinal field inspection logger capturing inspection date, observed condition (`good`, `deteriorated`, `damaged`, `obstructed`, `missing`), weather, lighting, road surface condition, pedestrian activity, optional traffic volume, optional inspection photograph, and an immediate **`Trigger Maintenance Alert Immediately`** escalation toggle.
  - Chronological timeline preserving every past inspection record and attached photo.

![FIXTRACE Inspection Management](screenshots/inspections.png)

---

## 7. Program & Speed Analytics (`/app/analytics`)

- **What works:**
  - Recharts visualizations powered by live SQL queries: **Intervention Category Distribution**, **Verification Outcomes**, **Maintenance Alert Lifecycle**, and **Inspection Completion Overview**.
  - **Log Speed / Safety Observation** dialog recording before/after mean speed, 85th percentile speed, speed-limit violation percentages, and observation windows.
  - Explicit **Data Integrity & Provenance Policy** distinguishing `MEASURED`, `DEMO DATA`, `ESTIMATED`, and `UNAVAILABLE` records (never fabricating causal crash reduction percentages).

![FIXTRACE Program & Speed Analytics](screenshots/analytics.png)

---

## 8. Pilot Monitor Dashboard (`/app/pilot`)

- **What works:**
  - Tracks pilot-readiness KPIs for **Safer Speeds on Rural Roads and Highways**: monitored locations, verified implementations, open alerts, inspection completion rate (`%`), evidence review backlog, total vs. measured speed observations.
  - Visualizes **Pilot Data Quality Indicators** (before/after pair completeness, sharpness/lighting checks, weather & lighting metadata coverage, human-reviewed AI percentage) alongside **EXIF privacy & GPS trust disclosures** and a **Speed Observation Provenance** chart.

![FIXTRACE Pilot Operations Dashboard](screenshots/pilot-monitor.png)

---

## 9. AI Decision Copilot (`/app/copilot`)

- **What works:**
  - Natural-language operations assistant grounded strictly in SQL records (locations, interventions, inspections, verifications, alerts, speed metrics) enhanced by your configured **Gemini API** (with automatic deterministic fallback if offline).
  - Supports quick operational prompts (immediate inspections, deteriorated assets, overdue alerts, missing evidence, site history summaries).
  - **Explainable Maintenance & Inspection Queue:** Ranks interventions `0–100` using transparent heuristic rules (severity, overdue days, unresolved alerts, damaged state) with one-click **`Human-Approve Escalation Alert`** and downloadable **Copilot Brief PDF** (9 structured sections).

![FIXTRACE AI Decision Copilot](screenshots/ai-copilot.png)

---

## 10. Maintenance Alert Center (`/app/alerts`)

- **What works:**
  - Manages open and in-progress alerts caused by damaged signs, foliage obstruction, impact-damaged crash barriers, or overdue inspections.
  - Filterable by alert status and severity, with workflow actions (`Acknowledge`, `Assign Crew`, `Resolve`) and **`Inspect Evidence ->`** deep links straight to the AI Verification Center.

![FIXTRACE Maintenance Alert Center](screenshots/maintenance-alerts.png)

---

## 11. Accountability Report Center (`/app/reports`)

- **What works:**
  - Previews complete site dossiers (road corridor metadata, GPS coordinates, original hazard, before/after imagery, AI confidence & recommended action, inspection compliance, and speed metrics).
  - One-click **Export Site PDF** (`/api/reports/export/{id}`) and **Authority Portfolio PDF** (`/api/reports/export-summary`) generated dynamically with ReportLab.

![FIXTRACE Accountability Report Center](screenshots/reports.png)

---

## 12. Administration & Settings (`/app/admin`)

- **What works:**
  - Live system diagnostics confirming **`API Status: HEALTHY (v1.0.0)`**, **`Gemini Vision Integration: Configured & Active`**, active RBAC role, and storage/production mode.
  - **Administrator Environment & Demo Data Controls:** Clean removal of synthetic demo rows (`Clear Synthetic Demo Records`).
  - **Registered Road Authorities & User/Role Management (RBAC):** Add new accounts, update user roles (`admin`, `authority`, `inspector`, `maintenance`, `evaluator`), and audit system activity in the **Evidence & Accountability Audit Log**.

![FIXTRACE Administration Panel](screenshots/admin.png)

---

## Current Operational Boundaries (Transparency Notes)

- **Real-World CV Accuracy Not Yet Validated:** Local detection uses `OpenCV-Road-Heuristic-Inspector v1.1.0` + optional pretrained COCO YOLO + optional Gemini Vision (`gemini-2.5-flash`). Custom Indian highway weights (`CUSTOM_INDIAN_MODEL_PATH`) require field dataset collection and training before real-world precision/recall can be claimed.
- **No Automated Safety Certification:** AI outputs and Copilot recommendations require authorized human review before sign-off or maintenance dispatch.
- **Synthetic vs. Measured Data:** When demo data is present in the database, records carry explicit `DEMO DATA` badges so they are never confused with real `MEASURED` field telemetry.
