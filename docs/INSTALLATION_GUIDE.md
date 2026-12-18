# FIXTRACE — Installation & Setup Guide

## Prerequisites

- **Python:** 3.12+ (recommended for backend & AI tooling)
- **Node.js:** 20+ and `npm`
- **Git**
- **Optional (Containerized PostgreSQL/PostGIS stack):** Docker Engine & Docker Compose

---

## 1. Clone the Repository

```bash
git clone https://github.com/Nitesh0517/fixtrace-ai.git
cd fixtrace-ai
```

---

## 2. Backend Setup (FastAPI + SQLite Development)

### Windows (PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Linux / macOS (Bash)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Backend API URL:** `http://127.0.0.1:8000`
- **Swagger / OpenAPI Docs:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/api/health`

By default, `backend/.env.example` configures `DEMO_MODE=false` with local SQLite (`sqlite:///.../fixtrace.db`). On first launch in production mode, visit `/login` to bootstrap the initial Administrator account. To load hackathon sample data instead, set `DEMO_MODE=true` in `backend/.env` or run the demo reset utility documented in [demo/START_DEMO.md](../demo/START_DEMO.md).

---

## 3. Frontend Setup (React + Vite)

Open a second terminal from the repository root:

### Windows (PowerShell)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

### Linux / macOS (Bash)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

- **Frontend URL:** `http://localhost:5173` (Vite proxies `/api/*` requests to `http://127.0.0.1:8000`, configurable via `VITE_PROXY_TARGET`).

---

## 4. Docker Compose Setup (PostGIS + Backend + Nginx Frontend)

```bash
cp backend/.env.example backend/.env
# Edit backend/.env to set a strong SECRET_KEY (>= 32 chars) and PostGIS DATABASE_URL if running in production mode
docker compose up --build
```

Services started by `docker-compose.yml`:
- `db`: `postgis/postgis:16-3.4` (`localhost:5432`)
- `backend`: FastAPI Uvicorn (`http://localhost:8000`)
- `frontend`: Nginx serving the production Vite build (`http://localhost:5173`)

---

## 5. Production Deployment Notes

See [docs/DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for Vercel frontend hosting, backend FastAPI deployment, `ENVIRONMENT=production` secret enforcement (`SECRET_KEY` >= 32 chars), Cloudinary object storage, and PostgreSQL/PostGIS configuration.
