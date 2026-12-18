from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Inspection(Base):
    __tablename__ = "inspections"

    id = Column(Integer, primary_key=True, index=True)
    intervention_id = Column(Integer, ForeignKey("interventions.id", ondelete="CASCADE"), nullable=False, index=True)
    inspector_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    inspection_date = Column(Date, nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    condition = Column(String(50), nullable=False)  # good, fair, deteriorated, damaged, missing, obstructed
    notes = Column(Text, nullable=True)
    findings = Column(Text, nullable=True)
    requires_maintenance = Column(Boolean, default=False, nullable=False)
    evidence_file_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True)
    weather_condition = Column(String(64), nullable=True)
    lighting_condition = Column(String(64), nullable=True)
    road_condition = Column(String(64), nullable=True)
    image_quality = Column(String(64), nullable=True)
    evidence_provenance = Column(String(64), nullable=True)
    traffic_volume_vpd = Column(Integer, nullable=True)
    pedestrian_activity = Column(String(32), nullable=True)
    gps_accuracy_m = Column(Float, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    intervention = relationship("Intervention", back_populates="inspections")
    inspector = relationship("User")
    evidence_file = relationship("EvidenceFile", foreign_keys=[evidence_file_id])
