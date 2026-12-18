from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models.alert import MaintenanceAlert
from app.models.user import ActivityLog


def log_activity(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    user_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> ActivityLog:
    entry = ActivityLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details,
        ip_address=ip_address,
    )
    db.add(entry)
    return entry


def maybe_create_alert_from_inspection(db: Session, intervention, inspection) -> Optional[MaintenanceAlert]:
    """Automatically generate a maintenance alert when an inspection reports deterioration, damage, or missing assets."""
    bad_conditions = {"deteriorated", "damaged", "missing", "obstructed"}
    if not inspection.requires_maintenance and inspection.condition not in bad_conditions:
        return None

    alert_type_map = {
        "missing": "missing_infrastructure",
        "damaged": "damaged_infrastructure",
        "deteriorated": "deteriorated_markings",
        "obstructed": "obstructed_sign",
    }
    alert_type = alert_type_map.get(inspection.condition, "damaged_infrastructure")
    severity = "critical" if inspection.condition in ("missing", "damaged") else "high"

    # Avoid duplicate open alert of same type for same intervention
    existing = (
        db.query(MaintenanceAlert)
        .filter(
            MaintenanceAlert.intervention_id == intervention.id,
            MaintenanceAlert.alert_type == alert_type,
            MaintenanceAlert.status != "resolved",
        )
        .first()
    )
    if existing:
        return existing

    alert = MaintenanceAlert(
        intervention_id=intervention.id,
        inspection_id=inspection.id,
        alert_type=alert_type,
        severity=severity,
        status="open",
        title=f"{inspection.condition.title()} {intervention.intervention_type.replace('_', ' ')} at {intervention.code}",
        description=(
            f"Field inspection on {inspection.inspection_date.isoformat()} reported condition '{inspection.condition}'. "
            f"Notes: {inspection.notes or 'No additional notes.'}"
        ),
        recommendation=f"Dispatch field crew to restore {intervention.intervention_type.replace('_', ' ')} and upload post-repair evidence.",
        is_demo=intervention.is_demo,
    )
    db.add(alert)
    intervention.status = "maintenance_required"
    if inspection.condition in ("damaged", "missing"):
        intervention.verification_status = "damaged"
    return alert
