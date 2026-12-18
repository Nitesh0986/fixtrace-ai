# FIXTRACE — Responsible AI Copilot Safeguards

## 1. Epistemic Transparency Architecture

Every response returned by `POST /api/copilot/query` and `POST /api/copilot/summarize` enforces structural separation between:
1. **`verified_database_facts`** — Direct statements formatted strictly from committed SQL rows.
2. **`ai_interpretation`** — Natural-language synthesis (via Gemini when configured and reachable, otherwise deterministic rule engine).
3. **`missing_information`** — Explicit gaps (missing before/after photos, pending human sign-off, `DEMO`/`UNAVAILABLE` speed surveys, or missing control corridors).
4. **`recommendations_requiring_human_approval`** — Actionable proposals explicitly tagged `requires_human_approval: true` and mapped to authorized roles.

---

## 2. Hard Prohibitions Enforced in Code & Prompts

The FIXTRACE AI Copilot is architecturally prevented from:
- **Auto-certifying road safety:** Visual object detections never trigger "safe" certification or override engineering compliance tests.
- **Auto-approving interventions:** Verification sign-offs (`POST /api/verification/{id}/review`) and Copilot escalations (`POST /api/copilot/actions/escalate`) require explicit authenticated human POST actions by authorized roles and log immutable entries to `activity_logs`.
- **Deleting audit history:** No Copilot endpoint can mutate or delete `ActivityLog`, `Inspection`, or historical `EvidenceFile` records.
- **Fabricating telemetry or unknown sites:** Unknown intervention codes or corridor names trigger an explicit gap notice (`"No exact matching corridor..."`) instead of synthetic facts.
- **Exposing API secrets:** `GEMINI_API_KEY` stays strictly inside backend `Settings` (`backend/app/core/config.py`) and is never bundled into frontend code or responses.

---

## 3. Server-Side Role-Based Access Control (RBAC)

- **Unauthenticated requests:** Rejected (`401 Unauthorized`) across all `/api/copilot/*` endpoints.
- **`evaluator` role:** Strictly read-only analytical scope (`403 Forbidden` on escalation endpoints; UI mutation triggers hidden).
- **`maintenance` role:** Scoped to maintenance repair priority and open alerts (prioritizes alerts assigned to the signed-in officer; `403 Forbidden` on oversight escalation).
- **`inspector` / `authority` / `admin`:** Can execute queries, evidence summaries, PDF brief exports, and authorized human-approved escalations.
