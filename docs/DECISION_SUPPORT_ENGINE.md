# FIXTRACE — Intelligent Decision Support & Prioritization Engine

## 1. Deterministic Query Intents

The Copilot retrieval engine (`copilot_service.py`) maps natural-language questions against real SQL records using deterministic classification and structured record retrieval:

1. `immediate_inspection` — Surfaces sites needing human inspection (`requires_human_inspection`, `not_detected`, `damaged`, overdue schedules, or priority score $\ge 50$).
2. `deteriorated_after_verification` — Finds corridors with prior `verified_visually` status that later entered `maintenance_required` or recorded deteriorated/damaged inspections.
3. `overdue_alerts` — Lists unresolved `MaintenanceAlert` rows aged $\ge 7$ days or linked to overdue scheduled inspections.
4. `incomplete_evidence` — Audits missing before/after images or low-quality frames (`low_light`, `blurry`, `overexposed`).
5. `road_history` — Retrieves full inspection chronology, weather/lighting notes, and alert history for a matched intervention code (`INT-001`) or location keyword.
6. `insufficient_verification` — Identifies interventions stuck in `pending_verification`, `partially_verified`, `not_detected`, or awaiting human review override.
7. `pending_maintenance` — Summarizes open/acknowledged/assigned maintenance alerts (prioritizing assigned crew work when queried by `maintenance` users).
8. `missing_effectiveness_data` — Audits missing baseline/follow-up speed surveys, non-`measured` data sources (`demo` / `unavailable`), and missing control corridors.

---

## 2. Explainable Maintenance Prioritization Rules (0–100)

Computed transparently by `compute_risk_prioritization_score`:

| Factor | Point Range | Input Signal |
|---|---|---|
| Original Hazard Severity | 10–42 | `low` (10), `medium` (20), `high` (32), `critical` (42) |
| Road Category | 10–18 | `National Highway` (18), `State Highway` (15), `Rural Road` (14), `Urban Arterial` (12) |
| Verification State + Uncertainty | 2–28 | `damaged` (22+6), `not_detected` (20+6), `requires_human_inspection` (16+6), `verified_visually` (2) |
| Infrastructure Condition | 0–16 | Latest inspection (`missing` 16, `damaged` 15, `deteriorated` 12, `obstructed` 11, `fair` 5, `good` 0, uninspected 8) |
| Inspection Age & Overdue Days | 0–20 | Months since inspection (max 10) + overdue follow-up penalty (max 10) |
| Open Alert Count & Age | 0–10 | Up to 8 pts per open alert + up to 4 pts for unresolved alert age ($\ge 7$ days/step) |
| Traffic Exposure | 3–12 | `low` (3), `moderate` (7), `high` (12) |

### Outputs & Disclaimers
- Generates `priority_tier` (`Immediate Priority`, `High Priority`, `Scheduled Monitoring`, `Routine`), plain-English `reasons`, `supporting_evidence`, `recommended_next_inspection`, and `suggested_maintenance_action`.
- Explicitly states it is an **operational triage rule index**, **never** a scientifically validated crash probability or accident prediction model.
