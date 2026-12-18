# FIXTRACE Demonstration Scenarios (DEMO DATA)

All 12 seeded interventions in `backend/app/seed_demo.py` and `demo/sample-data/images/` are clearly tagged `is_demo = True` (`DEMO DATA`).

## Three Core Submission Scenarios

- **Scenario A — Successful Intervention (`INT-009` + `INT-001_after.jpg`):** Register missing speed-limit sign → upload installation evidence (`INT-001_after.jpg`) → run OpenCV visual verification + homography comparison → record human authority review decision.
- **Scenario B — Infrastructure Deterioration (`INT-001` / `INT-003` / `INT-010`):** Previously verified infrastructure receives a subsequent inspection reporting damage (`damaged`) or obstruction (`obstructed`) → FIXTRACE preserves historical evidence and auto-generates a severity-ranked `MaintenanceAlert` for crew assignment.
- **Scenario C — Insufficient Evidence (`INT-012` + `SCENARIO_C_low_light_blur.jpg`):** Upload a poorly illuminated, blurry, partially occluded capture (`SCENARIO_C_low_light_blur.jpg`) → FIXTRACE detects `low_illumination`, `motion_or_focus_blur`, and `severe_occlusion_or_low_scene_contrast`, sets `requires_human_inspection` + `requires_human_review = true`, and refuses auto-approval.

## Extended Seeded Scenarios (`INT-001` – `INT-012`)
- **Speed & Safety Comparisons:** `INT-001`, `INT-002`, and `INT-004` contain paired before/after average speed, 85th percentile speed, and violation-rate `DEMO DATA` observations, contrasted with `INT-012` explicitly marked `UNAVAILABLE`.
