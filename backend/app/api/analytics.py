from datetime import date
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.alert import MaintenanceAlert
from app.models.effectiveness import EffectivenessMeasurement
from app.models.evidence import AIVerification, EvidenceFile
from app.models.inspection import Inspection
from app.models.intervention import Intervention, RoadLocation
from app.models.user import User
from app.schemas.alert import EffectivenessCreate, EffectivenessOut
from app.services.alert_service import log_activity
from app.services.geospatial_service import (
    cluster_maintenance_hotspots,
    compute_risk_prioritization_score,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Intelligence"])


class AssistantQuery(BaseModel):
    question: str


@router.get("/dashboard")
def get_dashboard_analytics(
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    location_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    interventions = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.inspections),
            joinedload(Intervention.alerts),
            joinedload(Intervention.ai_verifications),
            joinedload(Intervention.evidence_files),
        )
        .all()
    )

    if location_id is not None:
        interventions = [i for i in interventions if i.location_id == location_id]
    if search and search.strip():
        term = search.strip().lower()
        interventions = [
            i for i in interventions
            if term in i.code.lower()
            or term in i.title.lower()
            or (i.location and term in i.location.name.lower())
        ]
    if date_from is not None:
        interventions = [i for i in interventions if i.created_at.date() >= date_from]
    if date_to is not None:
        interventions = [i for i in interventions if i.created_at.date() <= date_to]

    filtered_ids = {i.id for i in interventions}
    all_locations = db.query(RoadLocation).order_by(RoadLocation.name).all()

    inspections = [
        ins for ins in db.query(Inspection).order_by(desc(Inspection.inspection_date)).all()
        if (not location_id and not search and not date_from and not date_to) or ins.intervention_id in filtered_ids
    ]
    alerts = [
        a for a in db.query(MaintenanceAlert).order_by(desc(MaintenanceAlert.created_at)).all()
        if (not location_id and not search and not date_from and not date_to) or a.intervention_id in filtered_ids
    ]

    today = date.today()
    registered_locations = len({i.location_id for i in interventions}) if (location_id or search or date_from or date_to) else len(all_locations)
    total_interventions = len(interventions)
    completed_interventions = sum(
        1 for i in interventions if i.status in ("implemented", "closed")
    )
    visually_verified = sum(
        1 for i in interventions if i.verification_status == "verified_visually"
    )
    pending_verification = sum(
        1
        for i in interventions
        if i.verification_status in ("pending_verification", "partially_verified", "requires_human_inspection")
    )
    open_alerts = [a for a in alerts if a.status != "resolved"]
    failed_or_uncertain = sum(
        1
        for i in interventions
        if i.verification_status in ("not_detected", "damaged", "requires_human_inspection", "partially_verified")
    )
    overdue_inspections = sum(
        1
        for i in interventions
        if i.next_inspection_due and i.next_inspection_due < today and i.status != "closed"
    )

    # Status distribution
    status_counts: Dict[str, int] = {}
    verif_counts: Dict[str, int] = {}
    type_counts: Dict[str, int] = {}
    for i in interventions:
        status_counts[i.status] = status_counts.get(i.status, 0) + 1
        verif_counts[i.verification_status] = verif_counts.get(i.verification_status, 0) + 1
        type_counts[i.intervention_type] = type_counts.get(i.intervention_type, 0) + 1

    # Condition trend from inspections grouped by month
    condition_by_month: Dict[str, Dict[str, int]] = {}
    for ins in inspections:
        m = ins.inspection_date.strftime("%Y-%m")
        if m not in condition_by_month:
            condition_by_month[m] = {"good": 0, "fair": 0, "deteriorated": 0, "damaged_or_missing": 0}
        if ins.condition == "good":
            condition_by_month[m]["good"] += 1
        elif ins.condition == "fair":
            condition_by_month[m]["fair"] += 1
        elif ins.condition == "deteriorated":
            condition_by_month[m]["deteriorated"] += 1
        else:
            condition_by_month[m]["damaged_or_missing"] += 1

    condition_trends = [
        {"month": k, **v} for k, v in sorted(condition_by_month.items())
    ]

    recent_inspections = [
        {
            "id": ins.id,
            "intervention_id": ins.intervention_id,
            "intervention_code": ins.intervention.code if ins.intervention else None,
            "intervention_title": ins.intervention.title if ins.intervention else None,
            "inspection_date": str(ins.inspection_date),
            "condition": ins.condition,
            "requires_maintenance": ins.requires_maintenance,
            "notes": ins.notes,
            "is_demo": ins.is_demo,
        }
        for ins in inspections[:6]
    ]

    critical_alerts = [
        {
            "id": a.id,
            "intervention_id": a.intervention_id,
            "intervention_code": a.intervention.code if a.intervention else None,
            "title": a.title,
            "severity": a.severity,
            "status": a.status,
            "alert_type": a.alert_type,
            "created_at": a.created_at.isoformat(),
            "is_demo": a.is_demo,
        }
        for a in open_alerts[:6]
    ]

    geo_points = [
        {
            "id": i.id,
            "code": i.code,
            "title": i.title,
            "location_name": i.location.name,
            "latitude": i.location.latitude,
            "longitude": i.location.longitude,
            "status": i.status,
            "verification_status": i.verification_status,
            "severity": i.severity,
            "is_demo": i.is_demo,
        }
        for i in interventions
        if i.location
    ]

    demo_count = sum(1 for i in interventions if i.is_demo)

    from app.models.user import ActivityLog
    recent_logs = (
        db.query(ActivityLog)
        .options(joinedload(ActivityLog.user))
        .order_by(desc(ActivityLog.created_at))
        .limit(8)
        .all()
    )
    recent_activity = [
        {
            "id": l.id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "actor": l.user.full_name if l.user else "System",
            "created_at": l.created_at.isoformat(),
        }
        for l in recent_logs
    ]

    pending_reviews = [
        {
            "verification_id": v.id,
            "intervention_id": i.id,
            "intervention_code": i.code,
            "intervention_title": i.title,
            "verification_status": v.verification_status,
            "confidence_score": v.confidence_score,
            "created_at": v.created_at.isoformat(),
        }
        for i in interventions
        for v in i.ai_verifications[:1]
        if v.requires_human_review and v.reviewed_at is None
    ][:6]

    recent_evidence = [
        {
            "id": ev.id,
            "intervention_id": ev.intervention_id,
            "intervention_code": next((x.code for x in interventions if x.id == ev.intervention_id), None),
            "file_type": ev.file_type,
            "evidence_source": ev.evidence_source,
            "image_quality_status": ev.image_quality_status,
            "created_at": ev.created_at.isoformat(),
            "is_demo": ev.is_demo,
        }
        for ev in sorted(
            [e for i in interventions for e in i.evidence_files],
            key=lambda x: x.created_at,
            reverse=True,
        )[:6]
    ]

    return {
        "kpis": {
            "registered_locations": registered_locations,
            "total_interventions": total_interventions,
            "completed_interventions": completed_interventions,
            "visually_verified": visually_verified,
            "pending_verification": pending_verification,
            "failed_or_uncertain": failed_or_uncertain,
            "maintenance_alerts": len(open_alerts),
            "overdue_inspections": overdue_inspections,
        },
        "contains_demo_data": demo_count > 0,
        "demo_record_count": demo_count,
        "locations_options": [{"id": l.id, "name": l.name} for l in all_locations],
        "status_distribution": [{"name": k, "value": v} for k, v in status_counts.items()],
        "verification_distribution": [{"name": k, "value": v} for k, v in verif_counts.items()],
        "type_distribution": [{"name": k, "value": v} for k, v in type_counts.items()],
        "condition_trends": condition_trends,
        "recent_inspections": recent_inspections,
        "recent_activity": recent_activity,
        "pending_reviews": pending_reviews,
        "recent_evidence": recent_evidence,
        "critical_alerts": critical_alerts,
        "geographic_distribution": geo_points,
    }


@router.get("/interventions")
def get_intervention_analytics(db: Session = Depends(get_db)):
    interventions = (
        db.query(Intervention)
        .options(joinedload(Intervention.location), joinedload(Intervention.inspections))
        .all()
    )
    alerts = db.query(MaintenanceAlert).all()
    by_category: Dict[str, int] = {}
    by_type: Dict[str, int] = {}
    by_severity: Dict[str, int] = {}
    by_verification: Dict[str, int] = {}
    for item in interventions:
        cat = item.location.road_category if item.location else "Unknown"
        by_category[cat] = by_category.get(cat, 0) + 1
        by_type[item.intervention_type] = by_type.get(item.intervention_type, 0) + 1
        by_severity[item.severity] = by_severity.get(item.severity, 0) + 1
        by_verification[item.verification_status] = by_verification.get(item.verification_status, 0) + 1

    alert_by_status: Dict[str, int] = {}
    for a in alerts:
        alert_by_status[a.status] = alert_by_status.get(a.status, 0) + 1

    today = date.today()
    insp_completed = sum(1 for i in interventions if len(i.inspections) > 0)
    insp_overdue = sum(
        1 for i in interventions if i.next_inspection_due and i.next_inspection_due < today and i.status != "closed"
    )
    insp_pending = max(0, len(interventions) - insp_completed)

    demo_count = sum(1 for i in interventions if i.is_demo)
    return {
        "total": len(interventions),
        "contains_demo_data": demo_count > 0,
        "by_road_category": [{"category": k, "count": v} for k, v in by_category.items()],
        "by_intervention_type": [{"type": k.replace("_", " "), "count": v} for k, v in by_type.items()],
        "by_severity": [{"severity": k, "count": v} for k, v in by_severity.items()],
        "by_verification_status": [{"status": k.replace("_", " "), "value": v} for k, v in by_verification.items()],
        "maintenance_by_status": [{"status": k.replace("_", " "), "count": v} for k, v in alert_by_status.items()],
        "inspection_completion": [
            {"stage": "Inspected", "count": insp_completed},
            {"stage": "Awaiting First Inspection", "count": insp_pending},
            {"stage": "Overdue Follow-up", "count": insp_overdue},
        ],
    }


def _serialize_effectiveness(rec: EffectivenessMeasurement, intervention: Optional[Intervention] = None) -> EffectivenessOut:
    target = intervention or rec.intervention
    return EffectivenessOut(
        id=rec.id,
        intervention_id=rec.intervention_id,
        intervention_code=target.code if target else None,
        intervention_title=target.title if target else None,
        period=rec.period,
        data_source_type=rec.data_source_type,
        measurement_window=rec.measurement_window,
        avg_speed_kmh=rec.avg_speed_kmh,
        median_speed_kmh=rec.median_speed_kmh,
        p85_speed_kmh=rec.p85_speed_kmh,
        speed_limit_kmh=rec.speed_limit_kmh,
        violation_rate_pct=rec.violation_rate_pct,
        vehicle_count=rec.vehicle_count,
        sample_size=rec.sample_size,
        speed_distribution=rec.speed_distribution,
        time_of_day_window=rec.time_of_day_window,
        traffic_volume_vph=rec.traffic_volume_vph,
        heavy_vehicle_pct=rec.heavy_vehicle_pct,
        weather_condition=rec.weather_condition,
        road_geometry_notes=rec.road_geometry_notes,
        enforcement_present=rec.enforcement_present,
        season_label=rec.season_label,
        study_design=rec.study_design,
        control_site_name=rec.control_site_name,
        control_avg_speed_kmh=rec.control_avg_speed_kmh,
        control_p85_speed_kmh=rec.control_p85_speed_kmh,
        accident_count=rec.accident_count,
        near_miss_count=rec.near_miss_count,
        notes=rec.notes,
        is_demo=rec.is_demo,
        recorded_at=rec.recorded_at,
    )


@router.get("/effectiveness")
def get_effectiveness_analytics(
    intervention_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(EffectivenessMeasurement).options(
        joinedload(EffectivenessMeasurement.intervention).joinedload(Intervention.location)
    )
    if intervention_id is not None:
        q = q.filter(EffectivenessMeasurement.intervention_id == intervention_id)

    records = q.order_by(EffectivenessMeasurement.intervention_id, EffectivenessMeasurement.period).all()

    grouped: Dict[int, Dict[str, Any]] = {}
    for rec in records:
        iid = rec.intervention_id
        if iid not in grouped:
            grouped[iid] = {
                "intervention_id": iid,
                "intervention_code": rec.intervention.code if rec.intervention else None,
                "intervention_title": rec.intervention.title if rec.intervention else None,
                "location_name": rec.intervention.location.name if rec.intervention and rec.intervention.location else None,
                "intervention_type": rec.intervention.intervention_type if rec.intervention else None,
                "is_demo": rec.is_demo,
                "before": None,
                "after": None,
                "deltas": None,
            }
        grouped[iid][rec.period] = _serialize_effectiveness(rec)

    for item in grouped.values():
        b = item["before"]
        a = item["after"]
        if b and a:
            net_did_avg = None
            if (
                a.avg_speed_kmh is not None
                and b.avg_speed_kmh is not None
                and a.control_avg_speed_kmh is not None
                and b.control_avg_speed_kmh is not None
            ):
                site_diff = a.avg_speed_kmh - b.avg_speed_kmh
                ctrl_diff = a.control_avg_speed_kmh - b.control_avg_speed_kmh
                net_did_avg = round(site_diff - ctrl_diff, 2)

            item["deltas"] = {
                "avg_speed_delta_kmh": round(a.avg_speed_kmh - b.avg_speed_kmh, 2)
                if (a.avg_speed_kmh is not None and b.avg_speed_kmh is not None)
                else None,
                "median_speed_delta_kmh": round(a.median_speed_kmh - b.median_speed_kmh, 2)
                if (a.median_speed_kmh is not None and b.median_speed_kmh is not None)
                else None,
                "p85_speed_delta_kmh": round(a.p85_speed_kmh - b.p85_speed_kmh, 2)
                if (a.p85_speed_kmh is not None and b.p85_speed_kmh is not None)
                else None,
                "violation_rate_delta_pct": round(a.violation_rate_pct - b.violation_rate_pct, 2)
                if (a.violation_rate_pct is not None and b.violation_rate_pct is not None)
                else None,
                "control_adjusted_did_avg_kmh": net_did_avg,
                "accident_delta": (a.accident_count - b.accident_count)
                if (a.accident_count is not None and b.accident_count is not None)
                else None,
                "near_miss_delta": (a.near_miss_count - b.near_miss_count)
                if (a.near_miss_count is not None and b.near_miss_count is not None)
                else None,
            }

    return {
        "comparisons": list(grouped.values()),
        "data_integrity_notice": "Metrics explicitly distinguish MEASURED field observations from DEMO DATA, ESTIMATED values, and UNAVAILABLE records. Observed speed differences do not prove causal impact without matched control corridors and Empirical Bayes evaluation.",
    }


@router.post("/effectiveness", response_model=EffectivenessOut, status_code=status.HTTP_201_CREATED)
def add_effectiveness_measurement(
    payload: EffectivenessCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector")),
):
    intervention = db.query(Intervention).filter(Intervention.id == payload.intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")

    rec = EffectivenessMeasurement(
        intervention_id=payload.intervention_id,
        period=payload.period,
        data_source_type=payload.data_source_type,
        measurement_window=payload.measurement_window,
        avg_speed_kmh=payload.avg_speed_kmh,
        median_speed_kmh=payload.median_speed_kmh,
        p85_speed_kmh=payload.p85_speed_kmh,
        speed_limit_kmh=payload.speed_limit_kmh,
        violation_rate_pct=payload.violation_rate_pct,
        vehicle_count=payload.vehicle_count,
        sample_size=payload.sample_size or payload.vehicle_count,
        speed_distribution=payload.speed_distribution,
        time_of_day_window=payload.time_of_day_window,
        traffic_volume_vph=payload.traffic_volume_vph,
        heavy_vehicle_pct=payload.heavy_vehicle_pct,
        weather_condition=payload.weather_condition,
        road_geometry_notes=payload.road_geometry_notes,
        enforcement_present=payload.enforcement_present,
        season_label=payload.season_label,
        study_design=payload.study_design,
        control_site_name=payload.control_site_name,
        control_avg_speed_kmh=payload.control_avg_speed_kmh,
        control_p85_speed_kmh=payload.control_p85_speed_kmh,
        accident_count=payload.accident_count,
        near_miss_count=payload.near_miss_count,
        notes=payload.notes,
        is_demo=(payload.data_source_type == "demo"),
    )
    db.add(rec)
    db.flush()
    log_activity(
        db,
        action="effectiveness_recorded",
        entity_type="effectiveness",
        entity_id=str(rec.id),
        user_id=current_user.id,
        details={"intervention": intervention.code, "period": rec.period, "source": rec.data_source_type},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(rec)
    return _serialize_effectiveness(rec, intervention)


@router.get("/risk-prioritization")
def get_risk_prioritization(db: Session = Depends(get_db)):
    interventions = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.inspections),
            joinedload(Intervention.alerts),
            joinedload(Intervention.ai_verifications),
        )
        .all()
    )
    scored = []
    for item in interventions:
        latest_insp = item.inspections[0] if item.inspections else None
        open_alerts = sum(1 for a in item.alerts if a.status != "resolved")
        scored.append(compute_risk_prioritization_score(item, latest_insp, open_alerts))
    scored.sort(key=lambda x: x["priority_score"], reverse=True)
    return scored


@router.get("/clusters")
def get_maintenance_clusters(radius_km: float = Query(45.0, ge=5.0, le=300.0), db: Session = Depends(get_db)):
    interventions = (
        db.query(Intervention)
        .options(joinedload(Intervention.location), joinedload(Intervention.alerts))
        .all()
    )
    return cluster_maintenance_hotspots(interventions, radius_km=radius_km)


@router.post("/assistant")
def query_inspection_assistant(payload: AssistantQuery, db: Session = Depends(get_db)):
    """
    Evidence-grounded AI Inspection Assistant that queries live database records
    to answer operational road-safety accountability questions.
    """
    q = payload.question.lower().strip()
    interventions = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.inspections),
            joinedload(Intervention.alerts),
            joinedload(Intervention.ai_verifications),
        )
        .all()
    )
    today = date.today()

    if "immediate" in q or "urgent" in q or "attention" in q or "priority" in q:
        scored = [
            compute_risk_prioritization_score(
                i,
                i.inspections[0] if i.inspections else None,
                sum(1 for a in i.alerts if a.status != "resolved"),
            )
            for i in interventions
        ]
        scored.sort(key=lambda x: x["priority_score"], reverse=True)
        top = scored[:5]
        return {
            "answer": f"Found {len([s for s in scored if s['priority_score'] >= 50])} interventions requiring high or immediate operational attention.",
            "records": [
                {
                    "code": s["code"],
                    "title": s["title"],
                    "location": s["location_name"],
                    "detail": f"Priority score {s['priority_score']}/100 ({s['priority_tier']})",
                }
                for s in top
            ],
        }

    if "unverified" in q or "pending" in q:
        unverif = [
            i
            for i in interventions
            if i.verification_status in ("pending_verification", "partially_verified", "not_detected", "requires_human_inspection")
        ]
        return {
            "answer": f"{len(unverif)} intervention(s) have not yet achieved full visual verification.",
            "records": [
                {
                    "code": i.code,
                    "title": i.title,
                    "location": i.location.name if i.location else "Unknown",
                    "detail": f"Verification status: {i.verification_status.replace('_', ' ')}",
                }
                for i in unverif
            ],
        }

    if "overdue" in q:
        overdue = [
            i
            for i in interventions
            if i.next_inspection_due and i.next_inspection_due < today and i.status != "closed"
        ]
        return {
            "answer": f"{len(overdue)} intervention(s) have overdue scheduled inspections as of {today.isoformat()}.",
            "records": [
                {
                    "code": i.code,
                    "title": i.title,
                    "location": i.location.name if i.location else "Unknown",
                    "detail": f"Inspection due on {i.next_inspection_due.isoformat()}",
                }
                for i in overdue
            ],
        }

    if "deteriorat" in q or "damag" in q or "missing" in q or "alert" in q:
        bad = [
            i
            for i in interventions
            if i.status == "maintenance_required"
            or i.verification_status == "damaged"
            or any(ins.condition in ("deteriorated", "damaged", "missing", "obstructed") for ins in i.inspections[:1])
        ]
        return {
            "answer": f"{len(bad)} location(s) show infrastructure deterioration, damage, or open maintenance flags.",
            "records": [
                {
                    "code": i.code,
                    "title": i.title,
                    "location": i.location.name if i.location else "Unknown",
                    "detail": f"Status: {i.status.replace('_', ' ')} | Latest condition: {i.inspections[0].condition if i.inspections else 'N/A'}",
                }
                for i in bad
            ],
        }

    # Search by intervention code e.g. INT-001
    for i in interventions:
        if i.code.lower() in q:
            verif = i.ai_verifications[0] if i.ai_verifications else None
            return {
                "answer": (
                    f"{i.code} ({i.title}): Status is '{i.status}', verification is '{i.verification_status}'. "
                    + (f"Latest AI evidence: {verif.explanation}" if verif else "No AI verification run yet.")
                ),
                "records": [
                    {
                        "code": i.code,
                        "title": i.title,
                        "location": i.location.name if i.location else "Unknown",
                        "detail": f"Confidence: {verif.confidence_score if verif else 'N/A'} | Inspections: {len(i.inspections)}",
                    }
                ],
            }

    open_alerts = sum(1 for i in interventions for a in i.alerts if a.status != "resolved")
    return {
        "answer": (
            f"Database summary: {len(interventions)} tracked interventions, "
            f"{sum(1 for i in interventions if i.verification_status == 'verified_visually')} visually verified, "
            f"and {open_alerts} open maintenance alerts. Ask about immediate priorities, unverified sites, overdue inspections, deteriorating locations, or a specific code like INT-001."
        ),
        "records": [],
    }


@router.get("/pilot")
def get_pilot_analytics(db: Session = Depends(get_db)):
    """Dedicated Phase 6 Pilot Monitoring & Data Quality KPIs."""
    locations = db.query(RoadLocation).all()
    interventions = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.inspections),
            joinedload(Intervention.alerts),
            joinedload(Intervention.evidence_files),
            joinedload(Intervention.ai_verifications),
            joinedload(Intervention.effectiveness_measurements),
        )
        .all()
    )
    evidence_files = db.query(EvidenceFile).all()
    verifications = db.query(AIVerification).all()
    inspections = db.query(Inspection).all()
    alerts = db.query(MaintenanceAlert).all()
    eff_records = db.query(EffectivenessMeasurement).all()

    total_int = len(interventions)
    verified_count = sum(1 for i in interventions if i.verification_status == "verified_visually")
    with_insp = sum(1 for i in interventions if len(i.inspections) > 0)
    inspection_completion_rate_pct = round((with_insp / total_int) * 100.0, 1) if total_int else 0.0

    review_backlog = sum(
        1 for v in verifications if v.requires_human_review and v.reviewed_at is None
    )
    open_alerts = [a for a in alerts if a.status != "resolved"]
    deteriorated_sites = [
        {
            "code": i.code,
            "title": i.title,
            "location": i.location.name if i.location else "Unknown",
            "status": i.status,
            "verification_status": i.verification_status,
            "is_demo": i.is_demo,
        }
        for i in interventions
        if i.status == "maintenance_required" or i.verification_status in ("damaged", "not_detected")
    ]

    # Data quality indicators
    before_after_pairs = sum(1 for i in interventions if i.before_image_url and i.after_image_url)
    adequate_images = sum(1 for e in evidence_files if e.image_quality_status == "adequate")
    flagged_low_quality = sum(
        1 for e in evidence_files if e.image_quality_status in ("low_light", "blurry", "overexposed")
    )
    inspections_with_env = sum(
        1
        for ins in inspections
        if ins.weather_condition and ins.weather_condition != "unavailable"
        and ins.lighting_condition and ins.lighting_condition != "unavailable"
    )
    exif_present_count = sum(1 for e in evidence_files if e.exif_gps_present)
    human_reviewed_verifs = sum(1 for v in verifications if v.reviewed_at is not None)

    speed_source_counts: Dict[str, int] = {"measured": 0, "demo": 0, "estimated": 0, "unavailable": 0}
    for r in eff_records:
        key = r.data_source_type if r.data_source_type in speed_source_counts else "unavailable"
        speed_source_counts[key] += 1

    demo_count = sum(1 for i in interventions if i.is_demo)
    return {
        "pilot_theme": "Safer Speeds on Rural Roads and Highways",
        "contains_demo_data": demo_count > 0,
        "demo_record_count": demo_count,
        "kpis": {
            "monitored_locations": len(locations),
            "registered_interventions": total_int,
            "verified_implementations": verified_count,
            "open_maintenance_alerts": len(open_alerts),
            "inspection_completion_rate_pct": inspection_completion_rate_pct,
            "evidence_review_backlog": review_backlog,
            "available_speed_observations": len(eff_records),
            "measured_speed_observations": speed_source_counts["measured"],
        },
        "speed_observation_provenance": [
            {"source": k, "count": v} for k, v in speed_source_counts.items()
        ],
        "data_quality_indicators": [
            {
                "metric": "Before & After Photo Pairs",
                "value": before_after_pairs,
                "total": total_int,
                "pct": round((before_after_pairs / total_int) * 100.0, 1) if total_int else 0.0,
            },
            {
                "metric": "Adequate Image Quality (Sharp & Lit)",
                "value": adequate_images,
                "total": len(evidence_files),
                "pct": round((adequate_images / len(evidence_files)) * 100.0, 1) if evidence_files else 0.0,
            },
            {
                "metric": "Inspections with Weather & Lighting Logged",
                "value": inspections_with_env,
                "total": len(inspections),
                "pct": round((inspections_with_env / len(inspections)) * 100.0, 1) if inspections else 0.0,
            },
            {
                "metric": "Human-Reviewed AI Verifications",
                "value": human_reviewed_verifs,
                "total": len(verifications),
                "pct": round((human_reviewed_verifs / len(verifications)) * 100.0, 1) if verifications else 0.0,
            },
        ],
        "evidence_integrity": {
            "total_evidence_files": len(evidence_files),
            "flagged_low_quality_images": flagged_low_quality,
            "exif_gps_present_count": exif_present_count,
            "gps_policy": "EXIF GPS is client-supplied and never treated as tamper-proof; stored photographs are EXIF-stripped for privacy.",
        },
        "deteriorated_or_flagged_sites": deteriorated_sites,
    }
