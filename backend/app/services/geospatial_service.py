from datetime import date, datetime, timezone
import math
from typing import Any, Dict, List


SEVERITY_WEIGHTS = {"low": 10, "medium": 20, "high": 32, "critical": 42}
ROAD_CATEGORY_WEIGHTS = {
    "National Highway": 18,
    "State Highway": 15,
    "Rural Road": 14,
    "Urban Arterial": 12,
}
VERIF_WEIGHTS = {
    "damaged": 22,
    "not_detected": 20,
    "requires_human_inspection": 16,
    "pending_verification": 14,
    "partially_verified": 10,
    "verified_visually": 2,
}
EXPOSURE_WEIGHTS = {"high": 12, "moderate": 7, "low": 3}


def compute_risk_prioritization_score(intervention, latest_inspection=None, open_alerts: int = 0) -> Dict[str, Any]:
    """
    Transparent, deterministic maintenance & inspection prioritization score (0-100).
    Explicitly NOT a validated crash-risk or accident probability prediction.
    """
    today = date.today()
    sev_pts = SEVERITY_WEIGHTS.get(intervention.severity, 15)
    road_pts = ROAD_CATEGORY_WEIGHTS.get(
        intervention.location.road_category if intervention.location else "", 10
    )
    verif_pts = VERIF_WEIGHTS.get(intervention.verification_status, 12)
    exp_pts = EXPOSURE_WEIGHTS.get(intervention.traffic_exposure or "moderate", 7)

    reasons: List[str] = []
    if intervention.severity in ("high", "critical"):
        reasons.append(f"Original hazard severity rated {intervention.severity.upper()}")

    # Condition & inspection age factor
    cond_pts = 0
    latest_condition = "uninspected"
    if latest_inspection:
        latest_condition = latest_inspection.condition
        cond_map = {
            "missing": 16,
            "damaged": 15,
            "deteriorated": 12,
            "obstructed": 11,
            "fair": 5,
            "good": 0,
        }
        cond_pts = cond_map.get(latest_condition, 6)
        if latest_condition in ("missing", "damaged", "deteriorated", "obstructed"):
            reasons.append(f"Latest inspection on {latest_inspection.inspection_date} recorded '{latest_condition}' condition")
        days_since = (today - latest_inspection.inspection_date).days
        age_pts = min(10, max(0, days_since // 30))
    else:
        cond_pts = 8
        age_pts = 6
        reasons.append("No follow-up field inspection recorded yet")

    overdue_days = 0
    overdue_pts = 0
    if intervention.next_inspection_due and intervention.next_inspection_due < today and intervention.status != "closed":
        overdue_days = (today - intervention.next_inspection_due).days
        overdue_pts = min(10, max(3, overdue_days // 5))
        reasons.append(f"Scheduled inspection overdue by {overdue_days} day(s) (due {intervention.next_inspection_due})")

    # Open alert age factor
    active_alerts = [a for a in (intervention.alerts or []) if a.status != "resolved"]
    oldest_alert_days = 0
    if active_alerts:
        now_utc = datetime.now(timezone.utc)
        ages = []
        for a in active_alerts:
            ca = a.created_at
            if ca is not None:
                if ca.tzinfo is None:
                    ca = ca.replace(tzinfo=timezone.utc)
                ages.append(max(0, (now_utc - ca).days))
        oldest_alert_days = max(ages) if ages else 0
        reasons.append(f"{len(active_alerts)} unresolved maintenance alert(s) (oldest age: {oldest_alert_days}d)")
    alert_bonus = min(10, open_alerts * 4 + (min(4, oldest_alert_days // 7)))

    # Verification uncertainty factor
    latest_verif = intervention.ai_verifications[0] if getattr(intervention, "ai_verifications", None) else None
    uncertainty_pts = 0
    if intervention.verification_status in ("not_detected", "damaged", "requires_human_inspection", "pending_verification"):
        uncertainty_pts = 6
        reasons.append(f"Verification state '{intervention.verification_status.replace('_', ' ')}' requires resolution")
    elif latest_verif and latest_verif.requires_human_review and not latest_verif.reviewed_at:
        uncertainty_pts = 5
        reasons.append("AI verification flagged for pending human authority review")

    raw_score = min(100, sev_pts + road_pts + verif_pts + exp_pts + cond_pts + age_pts + overdue_pts + alert_bonus + uncertainty_pts)

    if raw_score >= 75:
        tier = "Immediate Priority"
        next_insp = "Within 48 hours (urgent field dispatch)"
    elif raw_score >= 50:
        tier = "High Priority"
        next_insp = "Within 7 days"
    elif raw_score >= 30:
        tier = "Scheduled Monitoring"
        next_insp = "Within 30 days"
    else:
        tier = "Routine"
        next_insp = "Quarterly monitoring cycle (60-90 days)"

    if active_alerts:
        suggested_action = active_alerts[0].recommendation or f"Dispatch maintenance crew to resolve {active_alerts[0].title}."
    elif latest_condition in ("damaged", "missing", "deteriorated", "obstructed"):
        suggested_action = f"Schedule repair crew for {intervention.intervention_type.replace('_', ' ')} remediation and capture proof photograph."
    elif intervention.verification_status in ("pending_verification", "requires_human_inspection", "not_detected"):
        suggested_action = "Upload clear daylight after-intervention photograph and complete authorized human verification review."
    else:
        suggested_action = "Maintain periodic condition monitoring and collect control-matched speed survey where unavailable."

    return {
        "intervention_id": intervention.id,
        "code": intervention.code,
        "title": intervention.title,
        "location_name": intervention.location.name if intervention.location else "Unknown",
        "priority_score": raw_score,
        "priority_tier": tier,
        "reasons": reasons or ["Routine scheduled monitoring baseline"],
        "supporting_evidence": {
            "verification_status": intervention.verification_status,
            "latest_condition": latest_condition,
            "open_alerts_count": open_alerts,
            "oldest_alert_age_days": oldest_alert_days,
            "inspection_overdue_days": overdue_days,
            "confidence_score": latest_verif.confidence_score if latest_verif else None,
        },
        "recommended_next_inspection": next_insp,
        "suggested_maintenance_action": suggested_action,
        "disclaimer": "Transparent rule-based operational priority index based on severity, infrastructure condition, verification uncertainty, overdue status, alert age, and exposure; NOT a scientifically validated crash-risk prediction.",
        "factors": {
            "original_hazard_severity": {"value": intervention.severity, "points": sev_pts},
            "road_category": {
                "value": intervention.location.road_category if intervention.location else "Unknown",
                "points": road_pts,
            },
            "verification_status": {"value": intervention.verification_status, "points": verif_pts},
            "verification_uncertainty_points": uncertainty_pts,
            "infrastructure_condition": {"value": latest_condition, "points": cond_pts},
            "inspection_age_points": age_pts,
            "inspection_overdue_days": {"days": overdue_days, "points": overdue_pts},
            "traffic_exposure": {"value": intervention.traffic_exposure or "moderate", "points": exp_pts},
            "open_alerts_points": alert_bonus,
        },
    }


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


def cluster_maintenance_hotspots(interventions: List[Any], radius_km: float = 45.0) -> List[Dict[str, Any]]:
    """Group interventions needing maintenance or verification into spatial clusters."""
    flagged = [
        i
        for i in interventions
        if i.status == "maintenance_required"
        or i.verification_status in ("damaged", "not_detected", "requires_human_inspection", "pending_verification")
        or len([a for a in i.alerts if a.status != "resolved"]) > 0
    ]

    visited = set()
    clusters = []
    for idx, item in enumerate(flagged):
        if item.id in visited or not item.location:
            continue
        group = [item]
        visited.add(item.id)
        for other in flagged[idx + 1 :]:
            if other.id in visited or not other.location:
                continue
            dist = _haversine_km(
                item.location.latitude,
                item.location.longitude,
                other.location.latitude,
                other.location.longitude,
            )
            if dist <= radius_km:
                group.append(other)
                visited.add(other.id)

        avg_lat = sum(g.location.latitude for g in group) / len(group)
        avg_lon = sum(g.location.longitude for g in group) / len(group)
        clusters.append(
            {
                "cluster_id": f"CLU-{len(clusters) + 1:02d}",
                "center_lat": round(avg_lat, 5),
                "center_lon": round(avg_lon, 5),
                "radius_km": radius_km,
                "count": len(group),
                "region_hint": group[0].location.district or group[0].location.state or group[0].location.name,
                "intervention_codes": [g.code for g in group],
            }
        )
    return clusters
