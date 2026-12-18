# FIXTRACE — Security Audit Report

**Audit Date:** 2026-12-15  
**Target:** FastAPI Backend, Authentication, File Storage, AI Endpoints, and React Frontend.

---

## 1. Security Controls Verified

| Control | Implementation | Status |
| --- | --- | --- |
| **Password Hashing** | `bcrypt.hashpw()` with per-user random salt in `backend/app/core/security.py` | Verified |
| **JWT Signing & Expiry** | `PyJWT` HS256 with `exp` (`ACCESS_TOKEN_EXPIRE_MINUTES=720`) and `iat`; malformed `sub` handled safely with HTTP `401` | Verified (Hardened) |
| **Production Secret Guard** | `Settings.validate_production_secrets()` blocks startup if `ENVIRONMENT=production` uses default dev `SECRET_KEY` or `< 32` chars | Verified (Added) |
| **RBAC Enforcement** | `require_roles(...)` guards all mutations (`POST`/`PUT`/`PATCH`/`DELETE`), `/api/users` (`admin`/`authority`), and `/api/users` creation (`admin` only). `evaluator` is strictly read-only (`403` on mutations); `maintenance` cannot alter baseline hazard or GPS coordinates (`403`) | Verified (Hardened) |
| **File Upload Validation** | Extension whitelist (`.jpg`, `.jpeg`, `.png`), MIME check, empty-file rejection, 10 MB size cap, `Image.verify()` integrity check | Verified |
| **EXIF Privacy Stripping** | Images are re-encoded via Pillow into fresh buffers, stripping EXIF GPS/camera metadata before persistence | Verified |
| **Path Traversal Defense** | `/api/uploads/{filename}` enforces `Path(filename).name` + `resolve().is_relative_to(upload_path.resolve())` | Verified (Hardened) |
| **SQL Injection Defense** | SQLAlchemy ORM parameterized queries throughout; `sort_by` whitelisted via `ALLOWED_SORT_COLUMNS` | Verified (Hardened) |
| **XSS Defense** | React JSX escaping by default; no `dangerouslySetInnerHTML` usage anywhere in `frontend/src/` | Verified |
| **CORS & Rate Limiting** | Configurable `CORS_ORIGINS` list; sliding-window per-IP rate limiter (`RATE_LIMIT_REQUESTS_PER_MINUTE=180`) | Verified |
| **Secret Hygiene** | `.gitignore` excludes `.env`, `.env.local`, `backend/.env`, `frontend/.env`, and `*.db`; `.env.example` contains placeholders only | Verified |

---

## 2. Public Demo Credentials Advisory

- **Finding:** `LoginPage.tsx` and `README.md` intentionally include quick-fill demo personas (`*@fixtrace.gov.in` / `Fixtrace@2027`) for hackathon evaluation.
- **Production Mitigation:** Before any non-demo deployment:
  1. Set `ENVIRONMENT=production` and a cryptographically random `SECRET_KEY` (`openssl rand -hex 32`).
  2. Disable or remove seeded demo accounts from `seed_demo.py` or rotate all passwords immediately.
  3. Restrict `CORS_ORIGINS` strictly to the production Vercel domain.
  4. Replace the in-memory `_rate_buckets` rate limiter in `main.py` with a Redis-backed limiter when running multiple Uvicorn workers.

---

## 3. Responsible AI & Visual Data Privacy

- No facial recognition, gait tracking, or automatic number plate recognition (ANPR) is executed on uploaded road photographs.
- All automated CV verdicts explicitly disclose uncertainty and preserve original evidence hashes (`sha256_hash`) alongside an immutable `ActivityLog` trail.
