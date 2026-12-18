# FIXTRACE — Pilot Evaluation Template & KPI Scorecard

**Pilot Site / District Cohort:** ________________________________  
**Evaluation Period:** Week ___ to Week ___ (`YYYY-MM-DD` to `YYYY-MM-DD`)  
**Evaluating Authority / Independent Reviewer:** ________________________________  
**Data Provenance Scope Verified:** `[ ] MEASURED ONLY`   `[ ] INCLUDES DEMO FIXTURES (SEPARATED)`

---

## 1. Operational & Governance KPIs

| KPI | Collection Method / Endpoint | Target Threshold | Observed Result | Stakeholder Sign-Off | Acceptance Criteria |
|---|---|---|---|---|---|
| **Monitored Locations Registered** | DB count via `GET /api/analytics/pilot` (`monitored_locations`) | 15–25 treatment + 5+ control sites | | `authority` | Complete GPS + road category metadata for 100% of sites |
| **Before/After Photo Pair Completeness** | `GET /api/analytics/pilot` (`data_quality_indicators[0]`) | >= 90% of implemented sites | | `inspector` | Validated JPG/PNG, SHA-256 stored, EXIF stripped |
| **Adequate Image Quality Pass Rate** | OpenCV sharpness/luma check (`image_quality_status == "adequate"`) | >= 85% usable without re-capture | | `inspector` | Blurry/low-light frames automatically escalated for review |
| **Follow-Up Inspection Compliance** | `inspection_completion_rate_pct` on scheduled intervals | >= 85% completed on schedule | | `authority` / `inspector` | Weather, lighting, and road condition logged per visit |
| **Human-in-the-Loop Verification Coverage** | `human_reviewed_verifs / total_verifs` | **100%** of final decisions | | `authority` | Zero unreviewed AI auto-certifications |
| **Maintenance Alert Closure Time** | `alerts` timestamps (`created_at` -> `resolved_at`) | Acknowledge <= 48h; repair verified <= 14d | | `maintenance` | Repair proof photo uploaded before alert closure |

---

## 2. Speed Effectiveness KPIs (Theme: Safer Speeds on Rural Roads & Highways)

| Speed / Safety Indicator | Source & Provenance | Baseline (Before) | Follow-Up (After) | Control Site Delta (DiD) | Statistical / Confounder Check |
|---|---|---|---|---|---|
| **Mean Speed (km/h)** | `effectiveness_measurements.avg_speed_kmh` | | | | Check matching `time_of_day_window` & `weather_condition` |
| **Median Speed (km/h)** | `effectiveness_measurements.median_speed_kmh` | | | | Verify free-flow vehicle sample `vehicle_count >= 300` |
| **85th Percentile Speed (km/h)** | `effectiveness_measurements.p85_speed_kmh` | | | | Compare against corridor design & posted limit |
| **Speeding Rate (% > Limit)** | `effectiveness_measurements.violation_rate_pct` | | | | Note if `enforcement_present` changed between waves |
| **Crash / Near-Miss Records** | `accident_count`, `near_miss_count` | | | | Mark `UNAVAILABLE` if police FIR / EMP data missing; do **not** compute reduction % without 1–3 yr EB model |

---

## 3. Technical & AI Reliability Checklist

- [ ] Precision/Recall & False-Negative rate documented on local district test photos (`ai/evaluation.py`).
- [ ] Low-light / occluded frames correctly escalated to `requires_human_inspection`.
- [ ] PDF intervention dossiers (`/api/reports/export/{id}`) and Authority Portfolio Summary (`/api/reports/export-summary`) download cleanly with full limitations disclaimers.
- [ ] Independent `evaluator` role audited RBAC boundaries and verified audit trail (`activity_logs`).

---

## 4. Final Go / No-Go Pilot Recommendation

- `[ ] PASS — Approved for expanded multi-district deployment under PWD / DRSC supervision`
- `[ ] CONDITIONAL — Extend pilot to resolve missing speed telemetry or re-capture low-quality evidence`
- `[ ] NO-GO — Address critical operational or model-drift blockers identified below`

**Reviewer Remarks & Signatures:**
________________________________________________________________________
