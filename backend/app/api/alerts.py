from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.alert import MaintenanceAlert
from app.models.intervention import Intervention
from app.models.user import User
from app.schemas.alert import AlertCreate, AlertOut, AlertUpdate
from app.services.alert_service import log_activity

router = APIRouter(prefix="/api/alerts", tags=["Maintenance Alerts"])


def _serialize_alert(a: MaintenanceAlert) -> AlertOut:
    return AlertOut(
        id=a.id,
        intervention_id=a.intervention_id,
        intervention_code=a.intervention.code if a.intervention else None,
        intervention_title=a.intervention.title if a.intervention else None,
        location_name=a.intervention.location.name if a.intervention and a.intervention.location else None,
        inspection_id=a.inspection_id,
        alert_type=a.alert_type,
        severity=a.severity,
        status=a.status,
        title=a.title,
        description=a.description,
        recommendation=a.recommendation,
        assigned_to_id=a.assigned_to_id,
        assigned_to_name=a.assigned_to.full_name if a.assigned_to else None,
        resolved_at=a.resolved_at,
        is_demo=a.is_demo,
        created_at=a.created_at,
        updated_at=a.updated_at,
    )


@router.get("", response_model=List[AlertOut])
def list_alerts(
    status_filter: Optional[str] = Query(None, alias="status"),
    severity: Optional[str] = Query(None),
    intervention_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(MaintenanceAlert).options(
        joinedload(MaintenanceAlert.intervention).joinedload(Intervention.location),
        joinedload(MaintenanceAlert.assigned_to),
    )
    if status_filter:
        q = q.filter(MaintenanceAlert.status == status_filter)
    if severity:
        q = q.filter(MaintenanceAlert.severity == severity)
    if intervention_id is not None:
        q = q.filter(MaintenanceAlert.intervention_id == intervention_id)
    return [_serialize_alert(a) for a in q.order_by(desc(MaintenanceAlert.created_at)).all()]


@router.post("", response_model=AlertOut, status_code=status.HTTP_201_CREATED)
def create_alert(
    payload: AlertCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector", "maintenance")),
):
    intervention = db.query(Intervention).filter(Intervention.id == payload.intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")

    if payload.assigned_to_id is not None:
        assignee = db.query(User).filter(User.id == payload.assigned_to_id).first()
        if not assignee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned user not found.")

    alert = MaintenanceAlert(
        intervention_id=payload.intervention_id,
        inspection_id=payload.inspection_id,
        alert_type=payload.alert_type,
        severity=payload.severity,
        status="open",
        title=payload.title,
        description=payload.description,
        recommendation=payload.recommendation,
        assigned_to_id=payload.assigned_to_id,
        is_demo=intervention.is_demo,
    )
    db.add(alert)
    intervention.status = "maintenance_required"
    db.flush()

    log_activity(
        db,
        action="alert_created",
        entity_type="maintenance_alert",
        entity_id=str(alert.id),
        user_id=current_user.id,
        details={"intervention": intervention.code, "severity": alert.severity},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)


@router.patch("/{alert_id}", response_model=AlertOut)
def update_alert(
    alert_id: int,
    payload: AlertUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector", "maintenance")),
):
    alert = db.query(MaintenanceAlert).filter(MaintenanceAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")

    data = payload.model_dump(exclude_unset=True)
    if "assigned_to_id" in data and data["assigned_to_id"] is not None:
        assignee = db.query(User).filter(User.id == data["assigned_to_id"]).first()
        if not assignee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned user not found.")

    for k, v in data.items():
        setattr(alert, k, v)

    if data.get("status") == "resolved":
        alert.resolved_at = datetime.now(timezone.utc)
        if alert.intervention and alert.intervention.status == "maintenance_required":
            alert.intervention.status = "under_inspection"

    action_name = (
        "maintenance_assigned"
        if ("assigned_to_id" in data or data.get("status") == "assigned")
        else "alert_updated"
    )
    log_activity(
        db,
        action=action_name,
        entity_type="maintenance_alert",
        entity_id=str(alert.id),
        user_id=current_user.id,
        details=data,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)
