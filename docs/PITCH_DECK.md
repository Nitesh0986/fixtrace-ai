# FIXTRACE — 10-Slide Hackathon Pitch Deck Outline
**Event:** IIT Madras Road Safety Hackathon 2027  
**Theme:** Safer Speeds on Rural Roads and Highways (with Pedestrian Safety applications)

---

## Slide 1: Title & Team
- **Title:** FIXTRACE — Mission Control for Road Safety Infrastructure
- **Main Message:** *Every Intervention. Verified. Every Road. Accountable.*
- **Key Content:**
  - AI-Powered Road Safety Intervention Verification and Lifecycle Monitoring Platform
  - IIT Madras Road Safety Hackathon 2027 • Track: Safer Speeds on Rural Roads and Highways
  - Team / Developer Details *(insert presenter names & affiliation)*
- **Suggested Visual:** Dark-mode FIXTRACE Intelligence Dashboard header + project logo badge.
- **Speaker Notes:** Introduce FIXTRACE in one sentence: an independent verification and lifecycle monitoring platform ensuring road safety countermeasures are truly built, maintained, and evaluated.

## Slide 2: The Road Safety Problem
- **Title:** Fixes Are Funded — But Are They Still Working?
- **Main Message:** Safer speeds on rural roads and highways depend on signage, rumble strips, barriers, and crossings that physically endure.
- **Key Content:**
  - Common high-impact speed and pedestrian countermeasures: speed-limit signs, transverse rumble strips, curve chevrons, W-beam crash barriers, zebra crossings, and highway lighting.
  - Rural approaches and highway-village transitions experience rapid wear from monsoon weather, heavy freight axles, vegetation growth, and vehicle impacts.
- **Suggested Visual:** Side-by-side road infrastructure cards (speed sign, rumble strips, chevron, crash barrier, pedestrian crossing).
- **Speaker Notes:** Emphasize that India's road-safety challenge is not only identifying blackspots—it is ensuring deployed engineering countermeasures remain visible and intact.

## Slide 3: The Existing Monitoring Gap
- **Title:** The Accountability Void After Repairs Begin
- **Main Message:** Current systems track budgets and work orders, not long-term visual proof or post-installation condition.
- **Key Content:**
  - Lack of independent before-and-after photographic verification at GPS level.
  - Historical inspections get lost or overwritten; damaged or obstructed signs go unnoticed for months.
  - No unified link between physical infrastructure condition and before-and-after vehicle speed observations.
- **Suggested Visual:** Broken linear workflow diagram showing "Hazard Logged → Contract Closed → ??? (Unverified / Deteriorated)".
- **Speaker Notes:** Clarify that FIXTRACE is NOT another accident prediction map—it is an accountability and lifecycle verification system.

## Slide 4: The FIXTRACE Solution
- **Title:** Closed-Loop Infrastructure Accountability
- **Main Message:** FIXTRACE answers six operational questions for every road intervention across its full lifecycle.
- **Key Content:**
  1. What was the original hazard?
  2. What countermeasure was proposed?
  3. Was it actually implemented?
  4. Is it still in acceptable condition?
  5. Is it producing intended speed outcomes?
  6. Does it need reinspection or maintenance?
- **Suggested Visual:** FIXTRACE 6-Question Scorecard + Geospatial Map screenshot showing color-coded intervention markers.
- **Speaker Notes:** Walk briefly through how one intervention code (`INT-001`) connects GPS location, photo evidence, inspections, alerts, speed data, and PDF reports.

## Slide 5: How the Platform Works (8-Stage Lifecycle)
- **Title:** From Hazard Registration to Audited PDF Dossier
- **Main Message:** Every intervention follows an immutable, role-governed 8-stage chain of custody.
- **Key Content:**
  - Stages 1–4: Hazard Identified → Intervention Registered → Evidence Uploaded (EXIF-stripped) → AI-Assisted Verification.
  - Stages 5–8: Human Authority Review → Periodic Condition Monitoring → Maintenance Dispatch → Speed Effectiveness & PDF Report Export.
- **Suggested Visual:** Screenshot of FIXTRACE's 8-Stage Intervention Accountability Lifecycle grid.
- **Speaker Notes:** Highlight RBAC separation across Authority, Field Inspector, Maintenance Officer, Admin, and Read-Only Evaluator roles.

## Slide 6: AI & Computer Vision Architecture
- **Title:** Modular, Transparent & Fall-Safe Vision Pipeline
- **Main Message:** FIXTRACE separates ML object detection, OpenCV heuristic localization, perspective alignment, and human review.
- **Key Content:**
  - Hybrid stack: Configurable Ultralytics YOLO (`fixtrace_india_roads.pt` / COCO baseline) + deterministic OpenCV analyzers across 8 road-asset classes + optional Gemini Vision fallback.
  - Before-and-After comparison using ORB keypoint matching + RANSAC homography perspective alignment (`cv2.findHomography`), SSIM, and object deltas.
  - Explicit separation of `Implementation Detected` vs. `Condition Estimated` vs. `Functionality Not Established`.
- **Suggested Visual:** Architecture flow diagram + Before/After slider screenshot showing SVG bounding boxes and epistemic status strip.
- **Speaker Notes:** Be candid: pretrained COCO models do not cover Indian chevrons, rumble strips, or IRC-67 speed legends; we built a dataset ingestion/training pipeline (`ai/dataset/` + `ai/train.py`) and documented public dataset gaps (`IDD`, `MTSD`, `BDD100K`).

## Slide 7: Live Demonstration & Measurable Outputs
- **Title:** Working Prototype: Real Uploads, Alerts & Speed Telemetry
- **Main Message:** Every button, chart, alert, and PDF export runs against live backend APIs and a relational database.
- **Key Content:**
  - Scenario A: Speed-limit sign verification + human override audit trail.
  - Scenario B: Follow-up damaged inspection → automated Maintenance Alert → crew assignment.
  - Scenario C: Dark/blurry photo safely escalated (`requires_human_review = true`) rather than auto-approved.
  - Controlled 64-case synthetic benchmark (`ai/evaluation.py`): Precision `0.8235`, Recall `0.8000`, F1 `0.8116`, `95.8%` stress-case review escalation.
- **Suggested Visual:** Collage of PDF report export, Maintenance Alert card, and Speed Analytics chart with `DEMO DATA` provenance badge.
- **Speaker Notes:** Explicitly note that benchmark results are from a controlled synthetic suite, and speed charts separate `MEASURED`, `DEMO DATA`, `ESTIMATED`, and `UNAVAILABLE` records.

## Slide 8: Feasibility, Deployment & Scalability
- **Title:** Built on Open Standards for Public-Sector Deployment
- **Main Message:** Cloud-native, low-cost, and works offline-first without mandatory paid LLM APIs.
- **Key Content:**
  - Stack: React 18 + TypeScript + Leaflet/OSM + Recharts (`84.77 kB` initial JS bundle), FastAPI + SQLAlchemy + Alembic, PostgreSQL + PostGIS (SQLite fallback).
  - Storage: Local or Cloudinary object storage; Docker Compose + Render + Vercel deployment ready.
  - Privacy-by-design: EXIF GPS/camera metadata stripped at upload; zero facial recognition or license-plate tracking.
- **Suggested Visual:** 3-tier deployment diagram (Vercel ↔ Render FastAPI + CV ↔ PostgreSQL/PostGIS + Cloudinary).
- **Speaker Notes:** Emphasize zero external API lock-in: the core platform functions cleanly even if Gemini Vision is unconfigured.

## Slide 9: Responsible AI, Limitations & Adoption
- **Title:** Engineering Honesty Over Inflated Claims
- **Main Message:** Visual AI assists human road-safety auditors—it never replaces engineering certification.
- **Key Content:**
  - Current limitations: real-world Indian highway mAP is not yet established until field-annotated imagery is collected (`ai/REAL_WORLD_VALIDATION_PLAN.md`); cameras cannot measure night retroreflectivity or foundation bolt torque.
  - Speed evaluations explicitly disclose confounders (traffic volume, weather, enforcement, regression-to-mean).
  - Low-quality, night-time, occluded, or unsupported assets always escalate to human authority review.
- **Suggested Visual:** Screenshot of FIXTRACE's `UNVALIDATED ON REAL INDIAN ROADS` warning badge & uncertainty flags card.
- **Speaker Notes:** Reviewers value scientific honesty—explicitly explain why avoiding false safety certification is a core safety feature.

## Slide 10: Roadmap & Closing
- **Title:** From Prototype to Highway Accountability Standard
- **Main Message:** Practical path to field validation with road authorities and academic partners.
- **Key Content:**
  - Phase 1 (Next 3 Months): Annotate 1,000+ corridor-stratified Indian highway & rural audit images (`IDD` + `MTSD` + field captures) and train `fixtrace_india_roads.pt`.
  - Phase 2 (3–6 Months): Pilot integration with state highway inspection teams + radar/speed-gun CSV ingestion.
  - Phase 3 (6–12 Months): Multi-corridor longitudinal degradation analytics and open IRC audit schemas.
  - **Closing:** *"Road safety doesn't end when repairs begin. Every intervention, verified. Every road, accountable."*
- **Suggested Visual:** Clean 3-phase roadmap timeline + FIXTRACE brand lockup.
- **Speaker Notes:** Invite questions from the jury on architecture, CV evaluation methodology, or live demo workflows.
