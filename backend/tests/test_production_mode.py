from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app


def test_production_mode_starts_empty_and_blocks_demo_reset(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    get_settings.cache_clear()

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    def override_get_db():
        try:
            yield db
        finally:
            pass

    # Override module-level SessionLocal used by /api/health so it inspects the empty DB
    import app.main as main_mod
    monkeypatch.setattr(main_mod, "SessionLocal", SessionLocal)
    monkeypatch.setattr(main_mod, "engine", engine)
    main_mod.app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(main_mod.app) as c:
            health = c.get("/api/health").json()
            assert health["demo_mode"] is False
            assert health["needs_bootstrap"] is True

            dash = c.get("/api/analytics/dashboard").json()
            assert dash["contains_demo_data"] is False
            assert dash["kpis"]["total_interventions"] == 0
            assert dash["kpis"]["registered_locations"] == 0
            assert dash["critical_alerts"] == []

            # First user can bootstrap Admin in clean Production Mode
            reg = c.post(
                "/api/auth/register",
                json={
                    "email": "prod.admin@pwd.gov.in",
                    "full_name": "Production Chief Engineer",
                    "password": "StrongProdPassword!2027",
                    "role": "admin",
                },
            )
            assert reg.status_code == 201, reg.text
            assert reg.json()["user"]["role"] == "admin"
            hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # Register standalone road location with is_demo=False
            loc = c.post(
                "/api/locations",
                headers=hdr,
                json={
                    "name": "SH-48 Salem Bypass KM-14",
                    "road_category": "State Highway",
                    "road_type": "2-Lane Undivided",
                    "latitude": 11.6643,
                    "longitude": 78.1460,
                },
            )
            assert loc.status_code == 201, loc.text
            assert loc.json()["is_demo"] is False

            # Demo seeding endpoint must reject when DEMO_MODE=false
            deny = c.post("/api/admin/demo/reset", headers=hdr)
            assert deny.status_code == 403
    finally:
        main_mod.app.dependency_overrides.clear()
        db.close()
        monkeypatch.setenv("DEMO_MODE", "true")
        get_settings.cache_clear()
