# FIXTRACE — Field Pilot Implementation Plan

**Theme:** Safer Speeds on Rural Roads and Highways (Secondary Use Case: Pedestrian Crossings)  
**Pilot Status:** Proposed Supervised Research & Engineering Pilot (No official government partnership or statutory approval is claimed or implied)

---

## 1. Pilot Scope & Objectives

### Primary Objectives
1. Validate end-to-end digital accountability across 15–25 high-risk rural road and highway intervention sites from baseline hazard identification through post-implementation verification and periodic maintenance monitoring.
2. Measure operational inspection completion rates, evidence review turnaround times, and image-quality pass rates under genuine Indian field lighting, weather, and viewing-angle conditions.
3. Establish scientifically defensible baseline and post-intervention speed telemetry protocols (with matched control sites) without claiming causality from visual object detection alone.

### Prioritized Intervention Categories
1. **Speed-limit signage** (regulatory circular speed limits, school-zone/village speed zones)
2. **Warning signs** (sharp curve, narrow bridge, school/market ahead triangles)
3. **Chevron boards** (horizontal alignment delineation on highway curves)
4. **Rumble strips** (transverse speed-calming strips on village approaches and junctions)
5. **Road markings** (edgelines, centerlines, stop bars, speed-zone pavement legends)
6. **Crash barriers** (W-beam metal crash barriers at embankments and bridge approaches)
7. **Street lighting** (solar/grid intersection lighting at blackspots)
8. **Secondary Use Case — Pedestrian crossings** (zebra crossings and pedestrian warning signs near rural schools and transit stops)

---

## 2. Stakeholders & Role Permissions (RBAC)

| Stakeholder Group | FIXTRACE Role | Responsibilities During Pilot |
|---|---|---|
| District Road Safety Cell / Highway Executive Engineer | `authority` | Registers hazard locations & interventions, sets target completion dates, executes final human verification sign-off, approves maintenance work orders. |
| Junior / Field Civil Engineers | `inspector` | Captures geotagged before/after & follow-up photographs, logs weather/lighting/road condition metadata, records visual deterioration findings. |
| Highway Maintenance Contractor / Patrol Crew | `maintenance` | Acknowledges maintenance alerts, executes repairs, attaches post-repair photographic evidence. |
| Independent Academic / Road Safety Evaluators (IIT / NIT / Third-Party Auditors) | `evaluator` | Read-only auditing of speed effectiveness, evidence provenance, and KPI compliance; cannot alter evidence or override alerts. |
| Platform Administrator | `admin` | Manages pilot accounts, RBAC assignments, retention schedules, and audit logs. |

---

## 3. Required Permissions & Institutional Clearances

Before initiating field data collection on any corridor, the pilot team must obtain:
1. **Corridor Photography & Survey Authorization:** Written permission from the respective Public Works Department (PWD), District Magistrate / District Road Safety Committee (DRSC), or NHAI Project Implementation Unit (PIU) for roadside inspection stops and speed radar placement.
2. **Traffic Survey Safety Clearance:** Temporary roadside radar/pneumatic counter placement SOP approved by local traffic police; enumerators wear high-visibility PPE.
3. **Privacy & Data Handling Sign-off:** Adherence to `docs/DATA_GOVERNANCE.md` — automatic server-side EXIF stripping, no facial recognition, no ANPR/vehicle registration extraction.

---

## 4. Pilot Duration & Phased Schedule (16 Weeks)

| Phase | Weeks | Core Activities |
|---|---|---|
| **Phase 0: Mobilization & Site Selection** | Weeks 1–2 | Identify 15–25 treatment corridors + 5–10 matched untreated control corridors; train inspectors on `Inspections` & `AI Verification` SOPs; collect baseline ("Before") imagery and baseline 14-day speed surveys. |
| **Phase 1: Implementation & Initial Verification** | Weeks 3–6 | Authorities register corrective interventions; contractors deploy countermeasures; inspectors upload "After" evidence (`file_type=after`); AI flags candidates + human reviewer logs formal sign-off (`POST /api/verification/{id}/review`). |
| **Phase 2: Condition Monitoring & Escalation** | Weeks 7–14 | Scheduled follow-up inspections at Day 30 and Day 60 capturing weather/lighting/road wear; damaged/faded/obstructed assets trigger maintenance alerts; maintenance crews resolve & upload proof. |
| **Phase 3: Speed Evaluation & Authority Reporting** | Weeks 15–16 | Collect matched post-intervention speed surveys across treatment and control segments; compile Authority Portfolio PDFs; score outcomes against `docs/PILOT_EVALUATION_TEMPLATE.md`. |

---

## 5. Field Inspection, Implementation Verification & Maintenance Workflows

1. **Field Inspection Capture (`/app/inspections` & `/api/inspections`):**
   - Mandatory: `intervention_id`, `inspection_date`, `condition` (`good`, `fair`, `deteriorated`, `damaged`, `missing`, `obstructed`), `weather_condition`, `lighting_condition`, `road_condition`, `evidence_provenance`, `image_quality`.
   - Optional (never fabricated if unmeasured): `traffic_volume_vpd`, `pedestrian_activity`, self-reported `latitude`/`longitude`.
2. **Implementation Verification (`/app/verification` & `/api/verification/analyze`):**
   - Pipeline validates JPG/PNG, strips EXIF after recording unverified EXIF GPS notice, computes SHA-256 hash and OpenCV blur/brightness quality (`image_quality_status`), runs YOLO/OpenCV detection, and separates:
     1. Implementation Detection
     2. Visual Condition Estimation
     3. Functional Compliance (*Not established by imagery*)
     4. Safety Effectiveness (*Requires controlled speed/crash study*)
   - Uncertain, blurry, low-light, or unsupported-class frames automatically trigger `requires_human_review = true` and `requires_human_inspection`.
3. **Maintenance Escalation (`/app/alerts` & `/api/alerts`):**
   - Any inspection reporting `deteriorated`, `damaged`, `missing`, or `obstructed` automatically generates an open `MaintenanceAlert`, moves the intervention to `maintenance_required`, and enters the `/app/pilot` maintenance backlog until resolved with post-repair evidence.

---

## 6. Pilot Success Criteria

- **Evidence Completeness:** >= 90% of active pilot interventions maintain matched before-and-after evidence pairs with adequate image quality (`image_quality_status == "adequate"`).
- **Inspection Compliance:** >= 85% on-time follow-up inspection completion across active corridors.
- **Human-in-the-Loop Discipline:** 100% of verified/damaged statuses include a logged human reviewer decision and audit timestamp (`reviewed_at != null`).
- **Maintenance Turnaround:** Mean alert acknowledgement within 48 hours and documented repair closure rate tracked transparently via `/app/pilot`.
- **Methodological Honesty:** Zero unverified AI auto-certifications and 100% provenance tagging (`measured` vs `demo` vs `estimated` vs `unavailable`) on all speed/safety outputs.
