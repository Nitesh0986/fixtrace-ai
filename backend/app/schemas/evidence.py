from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class EvidenceFileOut(BaseModel):
    id: int
    intervention_id: int
    file_type: str
    original_filename: str
    stored_filename: str
    public_url: str
    content_type: str
    file_size_bytes: int
    sha256_hash: str
    width: Optional[int] = None
    height: Optional[int] = None
    evidence_source: str = "field_camera"
    captured_at: Optional[datetime] = None
    exif_gps_latitude: Optional[float] = None
    exif_gps_longitude: Optional[float] = None
    exif_gps_present: bool = False
    gps_trust_note: str = "EXIF/device GPS is self-reported and NOT verified as tamper-proof; EXIF stripped from saved file."
    reported_latitude: Optional[float] = None
    reported_longitude: Optional[float] = None
    image_quality_status: str = "unassessed"
    weather_condition: Optional[str] = None
    lighting_condition: Optional[str] = None
    privacy_note: str
    uploaded_by_id: Optional[int] = None
    uploaded_by_name: Optional[str] = None
    is_demo: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class DetectedObjectOut(BaseModel):
    object: str
    confidence: float
    visible_condition: str
    bbox: Optional[List[float]] = None
    source: str = "cv_pipeline"


class VerificationAnalyzeRequest(BaseModel):
    intervention_id: int
    after_evidence_id: int
    before_evidence_id: Optional[int] = None
    use_gemini: bool = True


class VerificationCompareRequest(BaseModel):
    intervention_id: int
    before_evidence_id: int
    after_evidence_id: int


class HumanReviewRequest(BaseModel):
    override_status: str = Field(..., description="verified_visually, partially_verified, not_detected, damaged, requires_human_inspection")
    review_notes: str = Field(..., min_length=3)


class AIVerificationOut(BaseModel):
    id: int
    intervention_id: int
    intervention_code: Optional[str] = None
    before_evidence_id: Optional[int] = None
    after_evidence_id: Optional[int] = None
    model_name: str
    model_version: str
    model_source: Optional[str] = None
    dataset_validation_status: Optional[str] = None
    validated_on_real_indian_roads: bool = False
    gemini_used: bool
    expected_infrastructure: str
    detected_objects: List[Dict[str, Any]]
    verification_status: str
    overall_condition: str
    confidence_score: float
    uncertainty_flags: List[str]
    explanation: str
    recommended_action: str
    comparison_summary: Optional[Dict[str, Any]] = None
    requires_human_review: bool
    human_reviewed_by_id: Optional[int] = None
    human_reviewed_by_name: Optional[str] = None
    human_override_status: Optional[str] = None
    human_review_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    evidence_sha256: Optional[str] = None
    evidence_source: Optional[str] = None
    evidence_quality_status: Optional[str] = None
    exif_gps_latitude: Optional[float] = None
    exif_gps_longitude: Optional[float] = None
    gps_trust_note: Optional[str] = None
    verification_layers: Optional[Dict[str, str]] = None
    is_demo: bool
    created_at: datetime

    model_config = {"from_attributes": True}
