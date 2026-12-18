# FIXTRACE — IIT Madras Road Safety Hackathon 2027 Submission Checklist

| # | Submission Requirement | Verification Status | Reference |
| --- | --- | --- | --- |
| 1 | Codebase hygiene check (no debug leftovers, no exposed API keys) | **Verified** | `.gitignore`, `.env.example` |
| 2 | Demo scenarios A (Successful), B (Deterioration), C (Insufficient Evidence) | **Verified** | `demo/reset_demo.py`, `demo/sample-data/images/` |
| 3 | Reliable offline-capable demo startup & reset workflow | **Verified** | `demo/START_DEMO.md` |
| 4 | Deployment readiness guide (Vercel, Render, PostGIS, Cloudinary, HTTPS, CORS) | **Verified** | `docs/DEPLOYMENT_GUIDE.md` |
| 5 | 2-minute demo video script with exact timing & narration | **Verified** | `demo/VIDEO_SCRIPT.md` |
| 6 | 10-slide pitch deck outline with speaker notes | **Verified** | `docs/PITCH_DECK.md` |
| 7 | Dataset research, 8-class taxonomy, prep pipeline, YOLO trainer & evaluation | **Verified** | `docs/INDIAN_ROAD_DATASETS.md`, `ai/` |
| 8 | Backend Pytest suite (`18/18` passed) | **Verified** | `backend/tests/` |
| 9 | Frontend Vitest (`7/7` passed) & Vite production build (`84.77 kB` entry JS) | **Verified** | `frontend/src/*.test.tsx` |
| 10 | Playwright browser 12-step E2E & mobile/desktop overflow check (`2/2` passed) | **Verified** | `frontend/e2e/workflow.spec.ts` |
| 11 | Clean source ZIP archive (excluding `.venv`, `node_modules`, `.env`, `*.db`, `dist`) | **Verified** | `FIXTRACE_submission_source.zip` |
