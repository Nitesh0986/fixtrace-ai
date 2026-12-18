# FIXTRACE — Project Overview

> **"Every Intervention. Verified. Every Road. Accountable."**

## 1. Context & Problem Statement

Road safety programs routinely identify crash-prone segments and implement engineering countermeasures such as speed-limit signage, chevron warning boards, rumble strips, thermoplastic road markings, crash barriers, pedestrian crossings, and street lighting. While planning and construction records capture when works are commissioned, authorities often lack a unified digital audit trail linking **initial hazard identification**, **post-implementation visual evidence**, **periodic field inspections**, **maintenance alerts**, and **longitudinal speed/safety observations**.

Developed for the **IIT Madras Road Safety Hackathon 2027** under the theme **"Safer Speeds on Rural Roads and Highways"** (with secondary support for pedestrian safety), **FIXTRACE** bridges this verification and lifecycle accountability gap.

---

## 2. Six Core Accountability Questions

FIXTRACE structures road intervention records to answer six operational questions throughout an asset's service life:

1. **What was the original road safety problem?** (`RoadLocation` + initial hazard metadata + before evidence)
2. **What corrective intervention was proposed?** (`Intervention` category, target completion date, expected outcome, authority assignment)
3. **Was the intervention actually implemented?** (Stage 3 post-implementation upload + AI-assisted analysis + mandatory human review)
4. **Is the infrastructure still in acceptable condition?** (Stage 4 follow-up inspections + ORB/SSIM change analysis + `MaintenanceAlert` generation)
5. **Is the intervention producing the intended safety outcome?** (Stage 5 speed & observation analytics separating `MEASURED`, `DEMO`, `ESTIMATED`, and `UNAVAILABLE` provenance)
6. **Does the location require another inspection or maintenance?** (Inspection compliance tracking, overdue schedules, explainable maintenance prioritization, PDF dossiers)

---

## 3. Target Infrastructure Scope

FIXTRACE currently focuses on eight highway and rural road countermeasure classes:

1. Speed-limit signs
2. Warning signs
3. Chevron signs / boards
4. Road markings
5. Pedestrian crossings
6. Crash barriers
7. Rumble strips
8. Streetlights

---

## 4. Operational Modes: Production vs. Demo

| Mode | Configuration | Behavior |
|---|---|---|
| **Production Mode (Default)** | `DEMO_MODE=false` | Starts with an empty intervention registry. Only real operator-entered records and `MEASURED` / user-submitted observations appear. First-run admin bootstrap is performed securely on `/login`. |
| **Hackathon Demo Mode** | `DEMO_MODE=true` | Seeds 12 sample interventions (`INT-001`–`INT-012`), synthetic inspection imagery, and scenario data explicitly tagged `is_demo=true` / `DEMO DATA`. See [docs/DEMO_MODE_GUIDE.md](DEMO_MODE_GUIDE.md) and [demo/START_DEMO.md](../demo/START_DEMO.md). |

---

## 5. Key Platform Capabilities

| Capability | Status | Summary |
|---|---|---|
| Geospatial Location & Intervention Registry | Implemented | PostGIS/SQLite coordinates, Leaflet corridor map, CRUD workflows, RBAC protection. |
| AI-Assisted Verification & Before/After Engine | Implemented (Heuristics + Optional YOLO/Gemini) | Local OpenCV + optional Ultralytics YOLO + optional Gemini Vision with ORB homography alignment and SSIM diagnostics. |
| Inspection & Maintenance Escalation Lifecycle | Implemented | Immutable timestamped evidence files, condition deterioration flags, overdue inspection tracking, alert workflow. |
| Speed & Safety Effectiveness Module | Implemented | Tracks mean speed, 85th percentile speed, violation rate, and explicit data provenance tags. |
| AI Decision Support Copilot | Implemented (Rule-Based + Optional Gemini) | Database-grounded natural-language querying, 0–100 explainable prioritization, 9-section decision brief PDF export. |
| Authority PDF Dossiers | Implemented | Single-site and portfolio ReportLab PDF exports with provenance disclaimers. |
| Real-World Indian Highway Validation | Not Yet Completed | Dataset pipeline and training scaffold (`ai/train.py`) exist, but custom India-specific weights have not yet been trained or field-validated. |
