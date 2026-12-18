from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.inspection import Inspection
from app.models.intervention import Intervention
from app.models.user import User
from app.schemas.inspection import InspectionCreate, InspectionOut, InspectionUpdate
from app.services.alert_service import log_activity, maybe_create_alert_from_inspection

router = APIRouter(prefix="/api/inspections", tags=["Inspections"])


def _serialize_inspection(ins: Inspection) -> InspectionOut:
    return InspectionOut(
        id=ins.id,
        intervention_id=ins.intervention_id,
        intervention_code=ins.intervention.code if ins.intervention else None,
        intervention_title=ins.intervention.title if ins.intervention else None,
        inspector_id=ins.inspector_id,
        inspector_name=ins.inspector.full_name if ins.inspector else "Field Inspector",
        inspection_date=ins.inspection_date,
        latitude=ins.latitude,
        longitude=ins.longitude,
        condition=ins.condition,
        notes=ins.notes,
        findings=ins.findings,
        requires_maintenance=ins.requires_maintenance,
        evidence_file_id=ins.evidence_file_id,
        evidence_url=ins.evidence_file.public_url if ins.evidence_file else None,
        weather_condition=ins.weather_condition,
        lighting_condition=ins.lighting_condition,
        road_condition=ins.road_condition,
        image_quality=ins.image_quality,
        evidence_provenance=ins.evidence_provenance,
        traffic_volume_vpd=ins.traffic_volume_vpd,
        pedestrian_activity=ins.pedestrian_activity,
        gps_accuracy_m=ins.gps_accuracy_m,
        is_demo=ins.is_demo,
        created_at=ins.created_at,
    )


@router.get("", response_model=List[InspectionOut])
def list_inspections(
    intervention_id: Optional[int] = Query(None),
    condition: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Inspection).options(
        joinedload(Inspection.intervention),
        joinedload(Inspection.inspector),
        joinedload(Inspection.evidence_file),
    )
    if intervention_id is not None:
        q = q.filter(Inspection.intervention_id == intervention_id)
    if condition:
        q = q.filter(Inspection.condition == condition)
    items = q.order_by(desc(Inspection.inspection_date), desc(Inspection.id)).all()
    return [_serialize_inspection(i) for i in items]


@router.post("", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: InspectionCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector", "maintenance")),
):
    intervention = db.query(Intervention).filter(Intervention.id == payload.intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")

    ins = Inspection(
        intervention_id=payload.intervention_id,
        inspector_id=current_user.id,
        inspection_date=payload.inspection_date,
        latitude=payload.latitude or (intervention.location.latitude if intervention.location else None),
        longitude=payload.longitude or (intervention.location.longitude if intervention.location else None),
        condition=payload.condition,
        notes=payload.notes,
        findings=payload.findings,
        requires_maintenance=payload.requires_maintenance or payload.condition in ("deteriorated", "damaged", "missing", "obstructed"),
        evidence_file_id=payload.evidence_file_id,
        weather_condition=payload.weather_condition or "unavailable",
        lighting_condition=payload.lighting_condition or "unavailable",
        road_condition=payload.road_condition or "unavailable",
        image_quality=payload.image_quality or ("no_photo" if not payload.evidence_file_id else "clear_usable"),
        evidence_provenance=payload.evidence_provenance or ("demo_synthetic" if intervention.is_demo else "field_inspector_capture"),
        traffic_volume_vpd=payload.traffic_volume_vpd,
        pedestrian_activity=payload.pedestrian_activity or "unavailable",
        gps_accuracy_m=payload.gps_accuracy_m,
        is_demo=intervention.is_demo,
    )
    db.add(ins)
    db.flush()

    intervention.inspection_date = payload.inspection_date
    if ins.requires_maintenance:
        maybe_create_alert_from_inspection(db, intervention, ins)

    log_activity(
        db,
        action="inspection_created",
        entity_type="inspection",
        entity_id=str(ins.id),
        user_id=current_user.id,
        details={"intervention": intervention.code, "condition": ins.condition},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(ins)
    return _serialize_inspection(ins)


@router.get("/{inspection_id}", response_model=InspectionOut)
def get_inspection(inspection_id: int, db: Session = Depends(get_db)):
    ins = (
        db.query(Inspection)
        .options(
            joinedload(Inspection.intervention),
            joinedload(Inspection.inspector),
            joinedload(Inspection.evidence_file),
        )
        .filter(Inspection.id == inspection_id)
        .first()
    )
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inspection not found.")
    return _serialize_inspection(ins)


@router.put("/{inspection_id}", response_model=InspectionOut)
def update_inspection(
    inspection_id: int,
    payload: InspectionUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector", "maintenance")),
):
    ins = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inspection not found.")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(ins, k, v)

    if ins.requires_maintenance or ins.condition in ("deteriorated", "damaged", "missing", "obstructed"):
        maybe_create_alert_from_inspection(db, ins.intervention, ins)

    log_activity(
        db,
        action="inspection_updated",
        entity_type="inspection",
        entity_id=str(ins.id),
        user_id=current_user.id,
        details={"updated_fields": list(data.keys())},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(ins)
    return _serialize_inspection(ins)
