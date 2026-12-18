from datetime import datetime
from typing import Dict, Optional
from pydantic import BaseModel, Field, field_validator


VALID_ALERT_SEVERITIES = {"low", "medium", "high", "critical"}
VALID_ALERT_STATUSES = {"open", "acknowledged", "assigned", "resolved"}


class AlertCreate(BaseModel):
    intervention_id: int
    inspection_id: Optional[int] = None
    alert_type: str = Field(..., min_length=2, max_length=64)
    severity: str = Field(default="high")
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=3)
    recommendation: Optional[str] = None
    assigned_to_id: Optional[int] = None

    @field_validator("severity")
    @classmethod
    def validate_sev(cls, v: str) -> str:
        if v not in VALID_ALERT_SEVERITIES:
            raise ValueError(f"Severity must be one of {sorted(VALID_ALERT_SEVERITIES)}")
        return v


class AlertUpdate(BaseModel):
    status: Optional[str] = None
    severity: Optional[str] = None
    assigned_to_id: Optional[int] = None
    recommendation: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_ALERT_STATUSES:
            raise ValueError(f"Status must be one of {sorted(VALID_ALERT_STATUSES)}")
        return v

    @field_validator("severity")
    @classmethod
    def validate_sev(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_ALERT_SEVERITIES:
            raise ValueError(f"Severity must be one of {sorted(VALID_ALERT_SEVERITIES)}")
        return v


class AlertOut(BaseModel):
    id: int
    intervention_id: int
    intervention_code: Optional[str] = None
    intervention_title: Optional[str] = None
    location_name: Optional[str] = None
    inspection_id: Optional[int] = None
    alert_type: str
    severity: str
    status: str
    title: str
    description: str
    recommendation: Optional[str] = None
    assigned_to_id: Optional[int] = None
    assigned_to_name: Optional[str] = None
    resolved_at: Optional[datetime] = None
    is_demo: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EffectivenessCreate(BaseModel):
    intervention_id: int
    period: str = Field(..., pattern="^(before|after)$")
    data_source_type: str = Field(default="measured", pattern="^(measured|demo|estimated|unavailable)$")
    measurement_window: Optional[str] = None
    avg_speed_kmh: Optional[float] = Field(None, ge=0, le=220)
    median_speed_kmh: Optional[float] = Field(None, ge=0, le=220)
    p85_speed_kmh: Optional[float] = Field(None, ge=0, le=220)
    speed_limit_kmh: Optional[float] = Field(None, ge=5, le=160)
    violation_rate_pct: Optional[float] = Field(None, ge=0, le=100)
    vehicle_count: Optional[int] = Field(None, ge=0)
    sample_size: Optional[int] = Field(None, ge=0)
    speed_distribution: Optional[Dict[str, float]] = None
    time_of_day_window: Optional[str] = Field(None, max_length=100)
    traffic_volume_vph: Optional[int] = Field(None, ge=0)
    heavy_vehicle_pct: Optional[float] = Field(None, ge=0, le=100)
    weather_condition: Optional[str] = Field(None, max_length=64)
    road_geometry_notes: Optional[str] = Field(None, max_length=255)
    enforcement_present: Optional[str] = Field(None, max_length=32)
    season_label: Optional[str] = Field(None, max_length=64)
    study_design: Optional[str] = Field("simple_before_after", max_length=64)
    control_site_name: Optional[str] = Field(None, max_length=160)
    control_avg_speed_kmh: Optional[float] = Field(None, ge=0, le=220)
    control_p85_speed_kmh: Optional[float] = Field(None, ge=0, le=220)
    accident_count: Optional[int] = Field(None, ge=0)
    near_miss_count: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = None


class EffectivenessOut(BaseModel):
    id: int
    intervention_id: int
    intervention_code: Optional[str] = None
    intervention_title: Optional[str] = None
    period: str
    data_source_type: str
    measurement_window: Optional[str] = None
    avg_speed_kmh: Optional[float] = None
    median_speed_kmh: Optional[float] = None
    p85_speed_kmh: Optional[float] = None
    speed_limit_kmh: Optional[float] = None
    violation_rate_pct: Optional[float] = None
    vehicle_count: Optional[int] = None
    sample_size: Optional[int] = None
    speed_distribution: Optional[Dict[str, float]] = None
    time_of_day_window: Optional[str] = None
    traffic_volume_vph: Optional[int] = None
    heavy_vehicle_pct: Optional[float] = None
    weather_condition: Optional[str] = None
    road_geometry_notes: Optional[str] = None
    enforcement_present: Optional[str] = None
    season_label: Optional[str] = None
    study_design: Optional[str] = None
    control_site_name: Optional[str] = None
    control_avg_speed_kmh: Optional[float] = None
    control_p85_speed_kmh: Optional[float] = None
    accident_count: Optional[int] = None
    near_miss_count: Optional[int] = None
    notes: Optional[str] = None
    is_demo: bool
    recorded_at: datetime

    model_config = {"from_attributes": True}
