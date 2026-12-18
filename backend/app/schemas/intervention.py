from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


VALID_SEVERITIES = {"low", "medium", "high", "critical"}
VALID_STATUSES = {
    "planned",
    "in_progress",
    "implemented",
    "under_inspection",
    "maintenance_required",
    "closed",
}
VALID_VERIFICATION_STATUSES = {
    "pending_verification",
    "verified_visually",
    "partially_verified",
    "not_detected",
    "damaged",
    "requires_human_inspection",
}


class RoadLocationBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    road_category: str = Field(..., min_length=2, max_length=100)
    road_type: str = Field(..., min_length=2, max_length=100)
    highway_code: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class RoadLocationCreate(RoadLocationBase):
    pass


class RoadLocationOut(RoadLocationBase):
    id: int
    geom_wkt: str
    is_demo: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class InterventionCreate(BaseModel):
    location: RoadLocationBase
    title: str = Field(..., min_length=3, max_length=255)
    identified_hazard: str = Field(..., min_length=3, max_length=255)
    severity: str = Field(default="high")
    intervention_type: str = Field(..., min_length=2, max_length=100)
    expected_outcome: str = Field(..., min_length=3)
    expected_safety_improvement: Optional[str] = None
    responsible_authority_id: Optional[int] = None
    status: str = Field(default="planned")
    target_completion_date: Optional[date] = None
    inspection_date: Optional[date] = None
    next_inspection_due: Optional[date] = None
    description: Optional[str] = None
    traffic_exposure: Optional[str] = Field(default="moderate")
    is_demo: bool = False

    @field_validator("severity")
    @classmethod
    def check_severity(cls, v: str) -> str:
        if v not in VALID_SEVERITIES:
            raise ValueError(f"Severity must be one of {sorted(VALID_SEVERITIES)}")
        return v

    @field_validator("status")
    @classmethod
    def check_status(cls, v: str) -> str:
        if v not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {sorted(VALID_STATUSES)}")
        return v


class InterventionUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    identified_hazard: Optional[str] = Field(None, min_length=3, max_length=255)
    severity: Optional[str] = None
    intervention_type: Optional[str] = None
    expected_outcome: Optional[str] = None
    expected_safety_improvement: Optional[str] = None
    responsible_authority_id: Optional[int] = None
    status: Optional[str] = None
    verification_status: Optional[str] = None
    target_completion_date: Optional[date] = None
    actual_completion_date: Optional[date] = None
    inspection_date: Optional[date] = None
    next_inspection_due: Optional[date] = None
    description: Optional[str] = None
    traffic_exposure: Optional[str] = None
    location: Optional[RoadLocationBase] = None

    @field_validator("severity")
    @classmethod
    def check_severity(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_SEVERITIES:
            raise ValueError(f"Severity must be one of {sorted(VALID_SEVERITIES)}")
        return v

    @field_validator("status")
    @classmethod
    def check_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_STATUSES:
            raise ValueError(f"Status must be one of {sorted(VALID_STATUSES)}")
        return v

    @field_validator("verification_status")
    @classmethod
    def check_verif(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_VERIFICATION_STATUSES:
            raise ValueError(f"Verification status must be one of {sorted(VALID_VERIFICATION_STATUSES)}")
        return v


class InterventionOut(BaseModel):
    id: int
    code: str
    location_id: int
    location: RoadLocationOut
    title: str
    identified_hazard: str
    severity: str
    intervention_type: str
    expected_outcome: str
    expected_safety_improvement: Optional[str] = None
    responsible_authority_id: Optional[int] = None
    authority_name: Optional[str] = None
    status: str
    verification_status: str
    target_completion_date: Optional[date] = None
    actual_completion_date: Optional[date] = None
    inspection_date: Optional[date] = None
    next_inspection_due: Optional[date] = None
    description: Optional[str] = None
    before_image_url: Optional[str] = None
    after_image_url: Optional[str] = None
    traffic_exposure: Optional[str] = None
    is_demo: bool
    created_at: datetime
    updated_at: datetime
    inspections_count: int = 0
    open_alerts_count: int = 0

    model_config = {"from_attributes": True}
