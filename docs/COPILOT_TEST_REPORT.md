# FIXTRACE — AI Copilot & Platform Verification Report

**Verified On:** `2026-12-15`  
**Workspace:** `C:\Users\nites\Desktop\Road`

---

## 1. Backend Pytest Suite (`.\.venv\Scripts\python.exe -m pytest -v`)

- **Result:** **25 passed**, 0 failed (`13.11s`)
- **Copilot Test Coverage (`backend/tests/test_copilot.py`):**
  - `test_copilot_requires_authentication` — Confirmed unauthenticated requests to `/api/copilot/query`, `/api/copilot/priorities`, and `/api/copilot/report/1` return `401 Unauthorized`.
  - `test_copilot_all_grounded_queries_and_ambiguous_fallback` — Verified all 8 natural-language intents return deterministic DB-grounded facts (`llm_provider="deterministic_rule_engine"`), explicit human approval flags, Responsible AI notice, and non-hallucinating fallback on unknown code `INT-999`.
  - `test_copilot_summarize_report_pdf_and_missing_id` — Verified `404` on nonexistent intervention ID (`99999`), evidence summarization (`POST /api/copilot/summarize`), 9-section report JSON (`GET /api/copilot/report/{id}`), and `%PDF` export (`GET /api/copilot/report/{id}/pdf`).
  - `test_copilot_prioritization_and_rbac_enforcement` — Verified role-scoped `maintenance` sorting (`assigned_to_current_user`), `evaluator` read-only framing + `403 Forbidden` on `/api/copilot/actions/escalate`, `maintenance` `403 Forbidden` on oversight escalation, and `authority` `201 Created` human-approved escalation.
  - `test_copilot_gemini_success_and_failure_fallback` — Verified automatic fallback to `deterministic_rule_engine` upon simulated `TimeoutError` AND grounded `gemini` synthesis upon mocked Gemini response without exposing `GEMINI_API_KEY`.
- **Pilot & Platform Coverage (`test_ai_pipeline.py`, `test_api_and_ai.py`, `test_dataset_and_ai_integration.py`, `test_pilot_and_governance.py`):** All 20 remaining backend tests passed.

---

## 2. Frontend Unit Tests (`npm test`)

- **Result:** **2 test files passed, 9 tests passed** (`3.34s`)
- Includes `Copilot` unauthenticated sign-in gate & authenticated priority queue + role scope test alongside Landing, Dashboard telemetry, Dashboard API error recovery, Login switcher, Evaluator RBAC gating, Verification Center, Intervention Registry, and Pilot Dashboard checks.

---

## 3. Production Build (`npm run build`)

- **Result:** `tsc -b && vite build` passed in `8.08s`
- **Bundle Output:**
  - `dist/assets/index-DOGLFs4j.js`: `86.46 kB` (`30.08 kB` gzip)
  - `dist/assets/CopilotPage-BF42HtrU.js`: `16.51 kB` (`4.65 kB` gzip)
  - `dist/assets/PilotDashboardPage-GlRcYjpT.js`: `8.42 kB` (`2.80 kB` gzip)

---

## 4. Browser E2E Verification (`npx playwright test --reporter=list`)

- **Result:** **2 passed** (`13.8s`) against isolated live servers (`http://127.0.0.1:15173` / `127.0.0.1:18000`)
- Verified end-to-end 12-step Authority -> Evidence Upload -> AI Verification -> Human Review -> Inspection -> Maintenance Alert -> PDF workflow plus desktop & mobile layout overflow checks.
