from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class RoadLocation(Base):
    __tablename__ = "road_locations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    road_category = Column(String(100), nullable=False)  # National Highway, State Highway, Rural Road, Urban Arterial
    road_type = Column(String(100), nullable=False)      # 2-Lane Undivided, 4-Lane Divided, Junction, Village Approach
    highway_code = Column(String(64), nullable=True)
    district = Column(String(120), nullable=True)
    state = Column(String(120), nullable=True)
    latitude = Column(Float, nullable=False, index=True)
    longitude = Column(Float, nullable=False, index=True)
    geom_wkt = Column(String(120), nullable=False)       # POINT(lon lat) for PostGIS/GeoJSON compatibility
    is_demo = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    interventions = relationship("Intervention", back_populates="location", cascade="all, delete-orphan")


class Intervention(Base):
    __tablename__ = "interventions"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(32), unique=True, index=True, nullable=False)  # e.g. INT-001
    location_id = Column(Integer, ForeignKey("road_locations.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    identified_hazard = Column(String(255), nullable=False)
    severity = Column(String(32), nullable=False, default="high")  # low, medium, high, critical
    intervention_type = Column(String(100), nullable=False)
    # e.g. speed_limit_sign, warning_sign, chevron_sign, road_markings, pedestrian_crossing, crash_barrier, rumble_strips, streetlight
    expected_outcome = Column(Text, nullable=False)
    expected_safety_improvement = Column(Text, nullable=True)
    responsible_authority_id = Column(Integer, ForeignKey("authorities.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(40), nullable=False, default="planned")
    # planned, in_progress, implemented, under_inspection, maintenance_required, closed
    verification_status = Column(String(50), nullable=False, default="pending_verification")
    # pending_verification, verified_visually, partially_verified, not_detected, damaged, requires_human_inspection
    target_completion_date = Column(Date, nullable=True)
    actual_completion_date = Column(Date, nullable=True)
    inspection_date = Column(Date, nullable=True)
    next_inspection_due = Column(Date, nullable=True)
    description = Column(Text, nullable=True)
    before_image_url = Column(String(500), nullable=True)
    after_image_url = Column(String(500), nullable=True)
    traffic_exposure = Column(String(40), nullable=True, default="moderate")  # low, moderate, high
    is_demo = Column(Boolean, default=False, nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    location = relationship("RoadLocation", back_populates="interventions")
    responsible_authority = relationship("Authority", back_populates="interventions")
    inspections = relationship("Inspection", back_populates="intervention", cascade="all, delete-orphan", order_by="desc(Inspection.inspection_date)")
    evidence_files = relationship("EvidenceFile", back_populates="intervention", cascade="all, delete-orphan")
    ai_verifications = relationship("AIVerification", back_populates="intervention", cascade="all, delete-orphan", order_by="desc(AIVerification.created_at)")
    alerts = relationship("MaintenanceAlert", back_populates="intervention", cascade="all, delete-orphan")
    effectiveness_measurements = relationship("EffectivenessMeasurement", back_populates="intervention", cascade="all, delete-orphan")
