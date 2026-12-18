from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class EffectivenessMeasurement(Base):
    __tablename__ = "effectiveness_measurements"

    id = Column(Integer, primary_key=True, index=True)
    intervention_id = Column(Integer, ForeignKey("interventions.id", ondelete="CASCADE"), nullable=False, index=True)
    period = Column(String(20), nullable=False)  # before, after
    data_source_type = Column(String(32), nullable=False, default="demo")
    # measured, demo, estimated, unavailable
    measurement_window = Column(String(120), nullable=True)
    avg_speed_kmh = Column(Float, nullable=True)
    median_speed_kmh = Column(Float, nullable=True)
    p85_speed_kmh = Column(Float, nullable=True)
    speed_limit_kmh = Column(Float, nullable=True)
    violation_rate_pct = Column(Float, nullable=True)
    vehicle_count = Column(Integer, nullable=True)
    sample_size = Column(Integer, nullable=True)
    speed_distribution = Column(JSON, nullable=True)
    time_of_day_window = Column(String(100), nullable=True)
    traffic_volume_vph = Column(Integer, nullable=True)
    heavy_vehicle_pct = Column(Float, nullable=True)
    weather_condition = Column(String(64), nullable=True)
    road_geometry_notes = Column(String(255), nullable=True)
    enforcement_present = Column(String(32), nullable=True)
    season_label = Column(String(64), nullable=True)
    study_design = Column(String(64), nullable=True, default="simple_before_after")
    control_site_name = Column(String(160), nullable=True)
    control_avg_speed_kmh = Column(Float, nullable=True)
    control_p85_speed_kmh = Column(Float, nullable=True)
    accident_count = Column(Integer, nullable=True)
    near_miss_count = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    recorded_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    intervention = relationship("Intervention", back_populates="effectiveness_measurements")
