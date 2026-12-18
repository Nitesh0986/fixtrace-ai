# FIXTRACE — Production Deployment Guide

> **Pre-Deployment Security Gate:** Do NOT deploy publicly with demo passwords (`Fixtrace@2027`), default `SECRET_KEY`, or open `CORS_ORIGINS`. Rotate all secrets and disable/remove demo seed accounts before exposing any public URL.

---

## 1. Target Cloud Architecture

- **Frontend:** Vercel (`frontend/`, static Vite build `dist/` over HTTPS)
- **Backend API:** Render Web Service (`backend/`, FastAPI + Uvicorn over HTTPS)
- **Database:** Managed PostgreSQL 16 with PostGIS extension
- **Evidence Storage:** Cloudinary (or S3-compatible object storage; local disk is ephemeral on Render/containers)

---

## 2. Database Setup (Managed PostgreSQL + PostGIS)

1. Provision a PostgreSQL 16 database and enable PostGIS:
   ```sql
   CREATE EXTENSION IF NOT EXISTS postgis;
   ```
2. Run Alembic schema migrations from `backend/`:
   ```bash
   export DATABASE_URL="postgresql+psycopg2://<user>:<password>@<host>:5432/fixtrace"
   alembic upgrade head
   ```
3. **Production Seed Hygiene:** In production, create initial administrator and authority accounts via secure CLI/migration or `/api/users` rather than relying on demo credentials.

---

## 3. Backend Hosting (Render)

- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/health` (verifies API status, storage backend, YOLO/Gemini config)
- **Required Environment Variables:**
  - `ENVIRONMENT=production` *(enforces strong `SECRET_KEY` check on startup)*
  - `DEBUG=false`
  - `DATABASE_URL=postgresql+psycopg2://...`
  - `SECRET_KEY=<64-char random hex secret>` *(e.g. `openssl rand -hex 32`)*
  - `CORS_ORIGINS=https://your-fixtrace-app.vercel.app`
  - `STORAGE_BACKEND=cloudinary`
  - `CLOUDINARY_CLOUD_NAME=...`
  - `CLOUDINARY_API_KEY=...`
  - `CLOUDINARY_API_SECRET=...`
  - `GEMINI_API_KEY=...` *(optional)*
  - `RATE_LIMIT_REQUESTS_PER_MINUTE=180`

> **Multi-Worker Note:** If scaling Uvicorn above 1 worker (`--workers > 1`), replace the in-memory `_rate_buckets` limiter in `backend/app/main.py` with a Redis-backed limiter.

---

## 4. Frontend Hosting (Vercel)

- **Root Directory:** `frontend`
- **Framework Preset:** Vite
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **Environment Variable:** `VITE_API_URL=https://your-fixtrace-api.onrender.com`
- **SPA Routing:** Add a `vercel.json` rewrite in `frontend/` if deep-linking `/app/*` routes directly:
  ```json
  { "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }] }
  ```

---

## 5. Logging, HTTPS & Container Deployment

- **HTTPS:** Terminated automatically at Vercel and Render load balancers; enforce HTTPS redirect and set `CORS_ORIGINS` strictly to `https://` origins.
- **Logging:** Structured Python logging (`%(asctime)s [%(levelname)s] %(name)s: %(message)s`) outputs to stdout/stderr for Render/Cloud log aggregation.
- **Docker Compose (Self-Hosted):** Configure production secrets in environment variables and run `docker compose up --build -d` (see [docker-compose.yml](file:///c:/Users/nites/Desktop/Road/docker-compose.yml)).
