from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


VALID_CONDITIONS = {"good", "fair", "deteriorated", "damaged", "missing", "obstructed"}


class InspectionCreate(BaseModel):
    intervention_id: int
    inspection_date: date
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    condition: str
    notes: Optional[str] = None
    findings: Optional[str] = None
    requires_maintenance: bool = False
    evidence_file_id: Optional[int] = None
    weather_condition: Optional[str] = Field(None, max_length=64)
    lighting_condition: Optional[str] = Field(None, max_length=64)
    road_condition: Optional[str] = Field(None, max_length=64)
    image_quality: Optional[str] = Field(None, max_length=64)
    evidence_provenance: Optional[str] = Field(None, max_length=64)
    traffic_volume_vpd: Optional[int] = Field(None, ge=0)
    pedestrian_activity: Optional[str] = Field(None, max_length=32)
    gps_accuracy_m: Optional[float] = Field(None, ge=0.0, le=50000.0)

    @field_validator("condition")
    @classmethod
    def validate_condition(cls, v: str) -> str:
        if v not in VALID_CONDITIONS:
            raise ValueError(f"Condition must be one of {sorted(VALID_CONDITIONS)}")
        return v


class InspectionUpdate(BaseModel):
    inspection_date: Optional[date] = None
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    condition: Optional[str] = None
    notes: Optional[str] = None
    findings: Optional[str] = None
    requires_maintenance: Optional[bool] = None
    evidence_file_id: Optional[int] = None
    weather_condition: Optional[str] = Field(None, max_length=64)
    lighting_condition: Optional[str] = Field(None, max_length=64)
    road_condition: Optional[str] = Field(None, max_length=64)
    image_quality: Optional[str] = Field(None, max_length=64)
    evidence_provenance: Optional[str] = Field(None, max_length=64)
    traffic_volume_vpd: Optional[int] = Field(None, ge=0)
    pedestrian_activity: Optional[str] = Field(None, max_length=32)
    gps_accuracy_m: Optional[float] = Field(None, ge=0.0, le=50000.0)

    @field_validator("condition")
    @classmethod
    def validate_condition(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_CONDITIONS:
            raise ValueError(f"Condition must be one of {sorted(VALID_CONDITIONS)}")
        return v


class InspectionOut(BaseModel):
    id: int
    intervention_id: int
    intervention_code: Optional[str] = None
    intervention_title: Optional[str] = None
    inspector_id: Optional[int] = None
    inspector_name: Optional[str] = None
    inspection_date: date
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    condition: str
    notes: Optional[str] = None
    findings: Optional[str] = None
    requires_maintenance: bool
    evidence_file_id: Optional[int] = None
    evidence_url: Optional[str] = None
    weather_condition: Optional[str] = None
    lighting_condition: Optional[str] = None
    road_condition: Optional[str] = None
    image_quality: Optional[str] = None
    evidence_provenance: Optional[str] = None
    traffic_volume_vpd: Optional[int] = None
    pedestrian_activity: Optional[str] = None
    gps_accuracy_m: Optional[float] = None
    is_demo: bool
    created_at: datetime

    model_config = {"from_attributes": True}
