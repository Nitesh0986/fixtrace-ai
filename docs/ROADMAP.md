# FIXTRACE — Implementation Status & Roadmap

This roadmap separates verified functionality in the current repository from partially complete components and planned future work.

---

## 1. Implemented (Verified in Codebase & Tests)

- **Role-Based Access Control & Audit Trail:** JWT (`PyJWT`) + `bcrypt` auth, 5 operational roles (`ADMIN`, `AUTHORITY`, `INSPECTOR`, `MAINTENANCE`, `EVALUATOR`), immutable `ActivityLog` auditing.
- **Full 6-Stage Intervention Lifecycle:** Geospatial location & countermeasure registration, evidence image storage (local disk / optional Cloudinary) with magic-byte validation & EXIF stripping, AI-assisted CV verification, follow-up inspections, maintenance alerts, speed observations, and ReportLab PDF dossiers.
- **Production vs. Demo Mode Separation:** `DEMO_MODE=false` default empty startup with secure first-run admin bootstrap; optional isolated `DEMO DATA` seeding and admin reset/clear endpoints.
- **Before-and-After Engine:** ORB feature matching, RANSAC homography alignment, and SSIM structural comparison diagnostics.
- **AI Decision Support Copilot:** SQL-grounded natural-language query handler, 0–100 explainable maintenance priority queue, 9-section Copilot PDF brief, deterministic fallback when `GEMINI_API_KEY` is absent.
- **Interactive Mission Control UI:** Lazy-loaded React 18 + Tailwind + Recharts + Leaflet command interface verified across desktop and mobile viewports.

---

## 2. Partially Implemented / Requires Field Validation

- **Indian Highway Computer Vision Weights:** Dataset ingestion, annotation validation, YAML config, and `ai/train.py` YOLO training scaffold are complete, **but custom Indian road model weights (`CUSTOM_INDIAN_MODEL_PATH`) have not yet been trained or evaluated on real Indian highway imagery**.
- **PostgreSQL + PostGIS Production Run:** Supported via SQLAlchemy/GeoAlchemy2 configuration and `docker-compose.yml`, while local automated test runs currently exercise in-memory SQLite.
- **Field Speed Impact Evaluation:** Backend/UI capture mean, median, and 85th percentile speeds, but statistical Empirical Bayes / control-corridor modeling requires longitudinal multi-site field data collection.

---

## 3. Planned Future Scope

1. **Curated Indian Road Dataset Training:** Fine-tune YOLOv8/YOLOv11 models on properly licensed IDD, MTSD, and field-annotated highway signs, chevron boards, rumble strips, and crash barriers (see [ai/REAL_WORLD_VALIDATION_PLAN.md](../ai/REAL_WORLD_VALIDATION_PLAN.md)).
2. **Longitudinal Controlled Pilot:** Execute supervised field trials along rural highways and blackspot corridors following [docs/FIELD_PILOT_PLAN.md](FIELD_PILOT_PLAN.md) and [docs/PILOT_EVALUATION_TEMPLATE.md](PILOT_EVALUATION_TEMPLATE.md).
3. **External Agency Interoperability:** Explore standardized schema exports compatible with road asset registries, IRAD/iRAD data workflows, and state PWD maintenance ticketing systems upon formal institutional integration.
4. **Offline-First Mobile Field PWA:** Synchronize geotagged inspection queues captured in low-connectivity rural corridors.
