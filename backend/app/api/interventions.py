from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.intervention import Intervention, RoadLocation
from app.models.user import User
from app.schemas.intervention import (
    InterventionCreate,
    InterventionOut,
    InterventionUpdate,
    RoadLocationCreate,
    RoadLocationOut,
)
from app.services.alert_service import log_activity

router = APIRouter(prefix="/api/interventions", tags=["Interventions"])
locations_router = APIRouter(prefix="/api/locations", tags=["Road Locations"])


@locations_router.get("", response_model=List[RoadLocationOut])
def list_locations(db: Session = Depends(get_db)):
    return db.query(RoadLocation).order_by(desc(RoadLocation.created_at)).all()


@locations_router.post("", response_model=RoadLocationOut, status_code=status.HTTP_201_CREATED)
def create_location(
    payload: RoadLocationCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector")),
):
    loc = RoadLocation(
        name=payload.name,
        road_category=payload.road_category,
        road_type=payload.road_type,
        highway_code=payload.highway_code,
        district=payload.district,
        state=payload.state,
        latitude=payload.latitude,
        longitude=payload.longitude,
        geom_wkt=f"POINT({payload.longitude} {payload.latitude})",
        is_demo=False,
    )
    db.add(loc)
    db.flush()
    log_activity(
        db,
        action="location_registered",
        entity_type="road_location",
        entity_id=str(loc.id),
        user_id=current_user.id,
        details={"name": loc.name, "road_category": loc.road_category},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(loc)
    return loc


def _serialize_intervention(item: Intervention) -> InterventionOut:
    open_alerts = sum(1 for a in item.alerts if a.status != "resolved")
    return InterventionOut(
        id=item.id,
        code=item.code,
        location_id=item.location_id,
        location=item.location,
        title=item.title,
        identified_hazard=item.identified_hazard,
        severity=item.severity,
        intervention_type=item.intervention_type,
        expected_outcome=item.expected_outcome,
        expected_safety_improvement=item.expected_safety_improvement,
        responsible_authority_id=item.responsible_authority_id,
        authority_name=item.responsible_authority.name if item.responsible_authority else None,
        status=item.status,
        verification_status=item.verification_status,
        target_completion_date=item.target_completion_date,
        actual_completion_date=item.actual_completion_date,
        inspection_date=item.inspection_date,
        next_inspection_due=item.next_inspection_due,
        description=item.description,
        before_image_url=item.before_image_url,
        after_image_url=item.after_image_url,
        traffic_exposure=item.traffic_exposure,
        is_demo=item.is_demo,
        created_at=item.created_at,
        updated_at=item.updated_at,
        inspections_count=len(item.inspections),
        open_alerts_count=open_alerts,
    )


def _generate_next_code(db: Session) -> str:
    last = db.query(Intervention).order_by(desc(Intervention.id)).first()
    next_num = (last.id + 1) if last else 1
    code = f"INT-{next_num:03d}"
    while db.query(Intervention).filter(Intervention.code == code).first():
        next_num += 1
        code = f"INT-{next_num:03d}"
    return code


@router.get("", response_model=List[InterventionOut])
def list_interventions(
    search: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    verification_status: Optional[str] = Query(None),
    intervention_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    db: Session = Depends(get_db),
):
    query = db.query(Intervention).options(
        joinedload(Intervention.location),
        joinedload(Intervention.responsible_authority),
        joinedload(Intervention.inspections),
        joinedload(Intervention.alerts),
    )

    if status_filter:
        query = query.filter(Intervention.status == status_filter)
    if verification_status:
        query = query.filter(Intervention.verification_status == verification_status)
    if intervention_type:
        query = query.filter(Intervention.intervention_type == intervention_type)
    if severity:
        query = query.filter(Intervention.severity == severity)
    if search:
        term = f"%{search.strip()}%"
        query = query.join(RoadLocation).filter(
            (Intervention.title.ilike(term))
            | (Intervention.code.ilike(term))
            | (Intervention.identified_hazard.ilike(term))
            | (RoadLocation.name.ilike(term))
            | (RoadLocation.district.ilike(term))
        )

    ALLOWED_SORT_COLUMNS = {
        "created_at",
        "updated_at",
        "code",
        "severity",
        "status",
        "verification_status",
        "target_completion_date",
        "inspection_date",
    }
    safe_sort = sort_by if sort_by in ALLOWED_SORT_COLUMNS else "created_at"
    sort_col = getattr(Intervention, safe_sort)
    order_fn = desc if sort_order.lower() == "desc" else asc
    items = query.order_by(order_fn(sort_col)).all()
    return [_serialize_intervention(i) for i in items]


@router.post("", response_model=InterventionOut, status_code=status.HTTP_201_CREATED)
def create_intervention(
    payload: InterventionCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector")),
):
    loc = RoadLocation(
        name=payload.location.name,
        road_category=payload.location.road_category,
        road_type=payload.location.road_type,
        highway_code=payload.location.highway_code,
        district=payload.location.district,
        state=payload.location.state,
        latitude=payload.location.latitude,
        longitude=payload.location.longitude,
        geom_wkt=f"POINT({payload.location.longitude} {payload.location.latitude})",
        is_demo=payload.is_demo,
    )
    db.add(loc)
    db.flush()

    intervention = Intervention(
        code=_generate_next_code(db),
        location_id=loc.id,
        title=payload.title,
        identified_hazard=payload.identified_hazard,
        severity=payload.severity,
        intervention_type=payload.intervention_type,
        expected_outcome=payload.expected_outcome,
        expected_safety_improvement=payload.expected_safety_improvement,
        responsible_authority_id=payload.responsible_authority_id or current_user.authority_id,
        status=payload.status,
        verification_status="pending_verification",
        target_completion_date=payload.target_completion_date,
        inspection_date=payload.inspection_date,
        next_inspection_due=payload.next_inspection_due,
        description=payload.description,
        traffic_exposure=payload.traffic_exposure,
        is_demo=payload.is_demo,
        created_by_id=current_user.id,
    )
    db.add(intervention)
    db.flush()

    log_activity(
        db,
        action="intervention_created",
        entity_type="intervention",
        entity_id=intervention.code,
        user_id=current_user.id,
        details={"title": intervention.title, "type": intervention.intervention_type},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(intervention)
    return _serialize_intervention(intervention)


@router.get("/{intervention_id}", response_model=InterventionOut)
def get_intervention(intervention_id: int, db: Session = Depends(get_db)):
    item = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.responsible_authority),
            joinedload(Intervention.inspections),
            joinedload(Intervention.alerts),
        )
        .filter(Intervention.id == intervention_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")
    return _serialize_intervention(item)


@router.put("/{intervention_id}", response_model=InterventionOut)
def update_intervention(
    intervention_id: int,
    payload: InterventionUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector", "maintenance")),
):
    item = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")

    update_data = payload.model_dump(exclude_unset=True)
    if current_user.role == "maintenance":
        # Maintenance officers can update operational status/dates/description, not baseline hazard or GPS
        disallowed = {"location", "identified_hazard", "expected_outcome"} & set(update_data.keys())
        if disallowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Maintenance role cannot alter baseline hazard or location GPS coordinates.",
            )

    loc_data = update_data.pop("location", None)
    if loc_data and item.location:
        for k, v in loc_data.items():
            setattr(item.location, k, v)
        item.location.geom_wkt = f"POINT({item.location.longitude} {item.location.latitude})"

    prev_status = item.status
    for k, v in update_data.items():
        setattr(item, k, v)

    action_name = (
        "intervention_status_changed"
        if "status" in update_data and update_data["status"] != prev_status
        else "intervention_updated"
    )
    log_activity(
        db,
        action=action_name,
        entity_type="intervention",
        entity_id=item.code,
        user_id=current_user.id,
        details={"updated_fields": list(update_data.keys()), "previous_status": prev_status, "new_status": item.status},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(item)
    return _serialize_intervention(item)


@router.delete("/{intervention_id}", status_code=status.HTTP_200_OK)
def delete_intervention(
    intervention_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority")),
):
    item = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")
    code = item.code
    db.delete(item)
    log_activity(
        db,
        action="intervention_deleted",
        entity_type="intervention",
        entity_id=code,
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"message": f"Intervention {code} deleted successfully.", "id": intervention_id}
