# FIXTRACE — Road Authority Adoption Strategy

**Target Scope:** State PWDs, District Road Safety Committees (DRSC), Rural Works Departments (PMGSY roads), and Highway Corridor Concessionaires / PIUs  
**Current Posture:** Standalone functional web platform ready for controlled pilot deployment; no live integration with government portals is claimed or active today.

---

## 1. Target Institutional Users & Operational Fit

1. **District Road Safety Committee (DRSC) / District Collector Cell:** Needs one consolidated map and verification backlog across PWD, rural, and municipal roads so sanctioned safety works do not disappear after contractor billing.
2. **State PWD / Highway Circle Engineers:** Use FIXTRACE for geotagged pre/post works verification before releasing retention money and tracking sign/marking durability across monsoon cycles.
3. **Maintenance Contractors / Incident Patrols:** Receive structured alert worklists (`acknowledged` -> `assigned` -> `resolved`) tied to specific GPS coordinates and defect photos.
4. **Academic Road Safety Auditors (e.g., IIT/NIT Road Safety Centres):** Audit anonymized speed measurements, image quality flags, and evidence completeness using `evaluator` read-only access.

---

## 2. Current Standalone Capabilities vs. Future Government Integrations

| Capability | Current Status in FIXTRACE | Future Integration Pathway (Post-Pilot) |
|---|---|---|
| Intervention & Asset Registry | **Implemented** (`/api/interventions`, PostGIS-ready WKT) | API sync with iRAD / eDAR blackspot IDs or State Road Asset Management Systems (RAMS) via standard REST/GeoJSON webhooks. |
| Evidence Upload & SHA-256 Chain | **Implemented** (Local disk or Cloudinary + EXIF strip) | State Data Centre (SDC) S3-compatible object storage with digital signature/NIC Parichay SSO. |
| Visual AI Verification & Human Review | **Implemented** (YOLO/OpenCV + optional Gemini + mandatory human review override) | Custom Indian-road YOLO weights trained under `ai/train.py` with district-level calibration. |
| Speed Effectiveness & DiD Analytics | **Implemented** (`/api/analytics/effectiveness`) | Automated ingestion from district radar counters / ATMS feeds. |
| Accountability Dossiers & Authority PDFs | **Implemented** (`/api/reports/export/{id}` & `/api/reports/export-summary`) | Standardized annexures for DRSC quarterly review meetings and contractor milestone sign-off. |

---

## 3. Data Ownership, Access Control & Privacy

- **Institutional Ownership:** The commissioning road authority retains 100% ownership of all corridor locations, uploaded photographs, inspection histories, and speed datasets.
- **Access Control:** Enforced server-side via JWT authentication and 5-tier RBAC (`admin`, `authority`, `inspector`, `maintenance`, `evaluator`), backed by an append-only `activity_logs` audit trail.
- **Privacy Compliance:** Server strips EXIF headers from every stored image, performs zero facial recognition and zero ANPR license-plate logging, and stores no raw driver identities.

---

## 4. Deployment Models, Procurement & Operational Cost Structure

### Deployment Options
1. **Managed Cloud Pilot (Recommended for Weeks 1–16):** Containerized FastAPI + PostgreSQL/PostGIS + React SPA + encrypted object storage. Fast onboarding, HTTPS, automated daily DB backups.
2. **State Data Centre (SDC) / NIC On-Premise Deployment:** `docker-compose.yml` or Kubernetes deployment inside government intranet with OpenCV/local YOLO fallback enabled so **zero external cloud AI API calls** leave state premises.

### Procurement & Sustainability
- Designed for modular open-standards procurement (no proprietary GIS lock-in; Leaflet + OpenStreetMap + standard PostgreSQL/PostGIS + FastAPI OpenAPI).
- Primary cost drivers during a district pilot are cloud DB/object storage, optional Vision API tokens (eliminable via local YOLO weights), field tablet connectivity, and periodic speed-survey enumerator hours — not per-seat proprietary SaaS licensing.

---

## 5. Training & Maintenance Responsibilities

- **Field Inspector Onboarding (2-hour hands-on workshop):** Framing before/after road photos to avoid backlight/blur, capturing weather/lighting context, understanding why AI flags uncertain frames for human check.
- **Authority & Maintenance Desk SOP (1-hour session):** Interpreting the 4-layer verification matrix (`Implementation` vs `Condition` vs `Functionality` vs `Safety`), executing human overrides, and closing maintenance alerts only with post-repair proof.
- **Platform Maintenance:** Automated health checks (`/api/health`), Alembic schema migrations, and quarterly AI precision/recall audits (`ai/evaluation.py`) against newly annotated local district road photographs.
