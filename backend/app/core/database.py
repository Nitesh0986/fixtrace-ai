from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import get_settings

settings = get_settings()

is_sqlite = settings.DATABASE_URL.startswith("sqlite")

engine_kwargs = {"pool_pre_ping": True}
if is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(settings.DATABASE_URL, **engine_kwargs)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_schema_columns(target_engine=engine) -> None:
    """Idempotently add newly introduced columns to existing SQLite/PostgreSQL tables."""
    migrations = {
        "evidence_files": [
            ("evidence_source", "VARCHAR(64) NOT NULL DEFAULT 'field_camera'"),
            ("captured_at", "DATETIME"),
            ("exif_gps_latitude", "FLOAT"),
            ("exif_gps_longitude", "FLOAT"),
            ("exif_gps_present", "BOOLEAN NOT NULL DEFAULT 0"),
            ("gps_trust_note", "VARCHAR(255) NOT NULL DEFAULT 'EXIF/device GPS is self-reported and NOT verified as tamper-proof; EXIF stripped from saved file.'"),
            ("reported_latitude", "FLOAT"),
            ("reported_longitude", "FLOAT"),
            ("image_quality_status", "VARCHAR(32) NOT NULL DEFAULT 'unassessed'"),
            ("weather_condition", "VARCHAR(64)"),
            ("lighting_condition", "VARCHAR(64)"),
        ],
        "inspections": [
            ("weather_condition", "VARCHAR(64)"),
            ("lighting_condition", "VARCHAR(64)"),
            ("road_condition", "VARCHAR(64)"),
            ("image_quality", "VARCHAR(64)"),
            ("evidence_provenance", "VARCHAR(64)"),
            ("traffic_volume_vpd", "INTEGER"),
            ("pedestrian_activity", "VARCHAR(32)"),
            ("gps_accuracy_m", "FLOAT"),
        ],
        "effectiveness_measurements": [
            ("median_speed_kmh", "FLOAT"),
            ("vehicle_count", "INTEGER"),
            ("speed_distribution", "JSON"),
            ("time_of_day_window", "VARCHAR(100)"),
            ("traffic_volume_vph", "INTEGER"),
            ("heavy_vehicle_pct", "FLOAT"),
            ("weather_condition", "VARCHAR(64)"),
            ("road_geometry_notes", "VARCHAR(255)"),
            ("enforcement_present", "VARCHAR(32)"),
            ("season_label", "VARCHAR(64)"),
            ("study_design", "VARCHAR(64) DEFAULT 'simple_before_after'"),
            ("control_site_name", "VARCHAR(160)"),
            ("control_avg_speed_kmh", "FLOAT"),
            ("control_p85_speed_kmh", "FLOAT"),
        ],
    }

    insp = inspect(target_engine)
    existing_tables = set(insp.get_table_names())
    is_sqlite_target = target_engine.dialect.name == "sqlite"

    with target_engine.begin() as conn:
        for table, cols in migrations.items():
            if table not in existing_tables:
                continue
            current_cols = {c["name"] for c in insp.get_columns(table)}
            for col_name, col_def in cols:
                if col_name not in current_cols:
                    pg_def = col_def.replace("DATETIME", "TIMESTAMP WITH TIME ZONE").replace("DEFAULT 0", "DEFAULT FALSE")
                    ddl_def = col_def if is_sqlite_target else pg_def
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {ddl_def}"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
