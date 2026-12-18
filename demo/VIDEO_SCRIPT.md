# FIXTRACE — 2-Minute Demo Video Script & Recording Guide

**Target Duration:** Exactly 2:00 (120 seconds)  
**Resolution:** 1920×1080 (60 fps or 30 fps), browser zoom 100%, clean desktop without notifications.

---

## Recording Pre-Flight Checklist
1. Run `backend\.venv\Scripts\python.exe demo\reset_demo.py` so the database is in clean baseline state.
2. Start backend (`uvicorn app.main:app --port 8000`) and frontend (`npm run dev`).
3. Pre-sign in as `authority@fixtrace.gov.in` in one browser tab and keep `demo/sample-data/images/` open in an OS file picker folder (`INT-001_after.jpg` and `SCENARIO_C_low_light_blur.jpg`).
4. **Avoid showing:** Terminal windows, code editors, password typing, browser bookmarks bar, or claiming demo numbers are official government statistics.

---

## Timestamped Script & Screen Transitions

### `0:00 – 0:20` | Road Safety Problem & Monitoring Gap
- **Visual:** Start on `/` (`LandingPage`), show headline *"Road Safety Doesn't End When Repairs Begin."* Scroll briefly to the interactive 6-stage lifecycle widget and click Stage 3 & Stage 4.
- **Narration:**
  > "Across India, authorities spend crores fixing dangerous highway blackspots—installing speed-limit signs, rumble strips, and crash barriers. Yet once contractors finish, a critical gap remains: who verifies the fix was actually installed, stays intact after monsoon wear, and actually slows traffic down? That's why we built FIXTRACE—an evidence-driven accountability platform for road-safety interventions."

### `0:20 – 0:45` | Dashboard & Geospatial Intervention Registry
- **Transition:** Click **Explore Intelligence Dashboard** (`/app/dashboard`), pause 4 seconds on the KPI cards & `DEMO DATA` tag, then navigate to **Geospatial Map** (`/app/map`). Click marker **`INT-001`** to open the side telemetry panel with Evidence Preview and Inspection History.
- **Narration:**
  > "FIXTRACE tracks every intervention from hazard identification to long-term monitoring. On the Intelligence Overview, authorities see pending verifications, open maintenance alerts, and risk priorities. On the Geospatial Map, every GPS-pinned countermeasure shows its verification status, maintenance alerts, and historical before-and-after photo evidence."

### `0:45 – 1:10` | Upload Before/After Evidence & Run AI Verification
- **Transition:** Navigate to **AI Verification** (`/app/verification`), select **`INT-009`** (*Speed-Limit 50 Sign*), click **After Photo (Run AI)**, upload `INT-001_after.jpg`. Drag the Before/After comparison slider back and forth and toggle **Boxes**.
- **Narration:**
  > "Let's verify a newly installed speed-limit sign at Chengalpattu Merge. When an inspector uploads a post-intervention photo, FIXTRACE strips EXIF metadata for privacy, compares before-and-after frames using ORB homography alignment, and overlays localized candidate regions. Crucially, FIXTRACE never auto-certifies safety—it separates what was visually detected from engineering functionality."

### `1:10 – 1:30` | Uncertainty Handling, Human Review & Deterioration
- **Transition:** First submit a human review note on `INT-009` (`"Verified sign placement"` → **Save Human Review Decision**). Next, switch to **`INT-012`** and upload `SCENARIO_C_low_light_blur.jpg` to show `requires_human_inspection` + low-illumination/blur uncertainty warnings. Then jump briefly to **Inspections** (`/app/inspections`) showing `INT-003` damaged follow-up.
- **Narration:**
  > "Authorities log formal human sign-offs in an immutable audit trail. And when evidence is dark, blurry, or occluded—like this night capture—FIXTRACE refuses false confidence, flags exact image-quality warnings, and escalates the case to human review. Follow-up inspections can also flag storm or impact damage without overwriting past records."

### `1:30 – 1:50` | Maintenance Alerts, Lifecycle & Speed Analytics
- **Transition:** Show **Alerts** (`/app/alerts`) clicking **Assign Crew** on an open ticket, scroll down on **AI Verification** (or open detail modal) to show the **8-Stage Lifecycle**, then open **Analytics** (`/app/analytics`) showing before/after Average Speed & 85th Percentile Speed charts and **Reports** (`/app/reports`) clicking **Export PDF Report**.
- **Narration:**
  > "Deteriorated inspections automatically generate maintenance alerts for crew dispatch, all tracked across an 8-stage chain of custody. In Speed Analytics, before-and-after average and 85th-percentile speeds are compared with strict provenance labels—never fabricating crash reductions—and exported into audit-ready PDF dossiers."

### `1:50 – 2:00` | Impact Potential & Closing Statement
- **Transition:** Return smoothly to `/` hero or `/app/dashboard` overview.
- **Narration & Closing Statement:**
  > "FIXTRACE turns one-time road repairs into verifiable, continuously monitored infrastructure—supporting Safer Speeds across India's rural roads and highways. Every intervention, verified. Every road, accountable."
