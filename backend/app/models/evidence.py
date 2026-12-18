from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class EvidenceFile(Base):
    __tablename__ = "evidence_files"

    id = Column(Integer, primary_key=True, index=True)
    intervention_id = Column(Integer, ForeignKey("interventions.id", ondelete="CASCADE"), nullable=False, index=True)
    file_type = Column(String(32), nullable=False, default="after")  # before, after, inspection
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    storage_path = Column(String(500), nullable=False)
    public_url = Column(String(500), nullable=False)
    content_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    evidence_source = Column(String(64), default="field_camera", nullable=False)
    captured_at = Column(DateTime(timezone=True), nullable=True)
    exif_gps_latitude = Column(Float, nullable=True)
    exif_gps_longitude = Column(Float, nullable=True)
    exif_gps_present = Column(Boolean, default=False, nullable=False)
    gps_trust_note = Column(
        String(255),
        default="EXIF/device GPS is self-reported and NOT verified as tamper-proof; EXIF stripped from saved file.",
        nullable=False,
    )
    reported_latitude = Column(Float, nullable=True)
    reported_longitude = Column(Float, nullable=True)
    image_quality_status = Column(String(32), default="unassessed", nullable=False)
    weather_condition = Column(String(64), nullable=True)
    lighting_condition = Column(String(64), nullable=True)
    privacy_note = Column(String(255), default="EXIF metadata stripped; no facial recognition or ANPR performed.", nullable=False)
    uploaded_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    intervention = relationship("Intervention", back_populates="evidence_files")
    uploaded_by = relationship("User")


class AIVerification(Base):
    __tablename__ = "ai_verifications"

    id = Column(Integer, primary_key=True, index=True)
    intervention_id = Column(Integer, ForeignKey("interventions.id", ondelete="CASCADE"), nullable=False, index=True)
    before_evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True)
    after_evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="SET NULL"), nullable=True)
    model_name = Column(String(120), nullable=False)
    model_version = Column(String(64), nullable=False)
    gemini_used = Column(Boolean, default=False, nullable=False)
    expected_infrastructure = Column(String(100), nullable=False)
    detected_objects = Column(JSON, nullable=False, default=list)
    verification_status = Column(String(50), nullable=False)
    overall_condition = Column(String(50), nullable=False)
    confidence_score = Column(Float, nullable=False)
    uncertainty_flags = Column(JSON, nullable=False, default=list)
    explanation = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    comparison_summary = Column(JSON, nullable=True)
    requires_human_review = Column(Boolean, default=True, nullable=False)
    human_reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    human_override_status = Column(String(50), nullable=True)
    human_review_notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    intervention = relationship("Intervention", back_populates="ai_verifications")
    before_evidence = relationship("EvidenceFile", foreign_keys=[before_evidence_id])
    after_evidence = relationship("EvidenceFile", foreign_keys=[after_evidence_id])
    reviewed_by = relationship("User", foreign_keys=[human_reviewed_by_id])
