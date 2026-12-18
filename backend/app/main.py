from collections import defaultdict
from contextlib import asynccontextmanager
import logging
import time

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine, ensure_schema_columns
from app.api import (
    alerts,
    analytics,
    auth,
    copilot,
    evidence,
    inspections,
    interventions,
    reports,
    users,
    verification,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("fixtrace")

settings = get_settings()

# Sliding-window in-memory rate limiter
_rate_buckets: dict[str, list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(app: FastAPI):
    import app.models  # noqa: F401
    runtime_settings = get_settings()
    Base.metadata.create_all(bind=engine)
    ensure_schema_columns(engine)
    if runtime_settings.DEMO_MODE:
        from app.seed_demo import seed_demo_data

        db = SessionLocal()
        try:
            seed_demo_data(db)
        finally:
            db.close()
    logger.info("FIXTRACE API started (environment=%s, demo_mode=%s)", runtime_settings.ENVIRONMENT, runtime_settings.DEMO_MODE)
    yield


app = FastAPI(
    title="FIXTRACE — Road Safety Intervention Verification Platform",
    description="AI-Powered Road Safety Intervention Verification, Geospatial Monitoring, and Lifecycle Accountability API.",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if settings.ENVIRONMENT == "test":
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = 60.0
    bucket = [t for t in _rate_buckets[client_ip] if now - t < window]
    if len(bucket) >= settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Please retry shortly."},
        )
    bucket.append(now)
    _rate_buckets[client_ip] = bucket
    return await call_next(request)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error occurred. Please check server logs."},
    )


app.include_router(auth.router)
app.include_router(interventions.router)
app.include_router(interventions.locations_router)
app.include_router(inspections.router)
app.include_router(evidence.router)
app.include_router(verification.router)
app.include_router(analytics.router)
app.include_router(alerts.router)
app.include_router(reports.router)
app.include_router(users.router)
app.include_router(copilot.router)


@app.get("/api/health", tags=["System"])
def health_check():
    from app.models.user import User

    runtime_settings = get_settings()
    db = SessionLocal()
    try:
        user_count = db.query(User).count()
    finally:
        db.close()
    return {
        "status": "healthy",
        "service": runtime_settings.APP_NAME,
        "version": runtime_settings.APP_VERSION,
        "demo_mode": runtime_settings.DEMO_MODE,
        "needs_bootstrap": user_count == 0,
        "storage_backend": runtime_settings.STORAGE_BACKEND,
        "gemini_configured": bool(runtime_settings.GEMINI_API_KEY),
        "yolo_enabled": runtime_settings.ENABLE_YOLO,
    }
