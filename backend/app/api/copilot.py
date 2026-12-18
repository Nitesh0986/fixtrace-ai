from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.alert import MaintenanceAlert
from app.models.intervention import Intervention
from app.models.user import User
from app.schemas.copilot import (
    CopilotDecisionReport,
    CopilotQueryRequest,
    CopilotResponse,
    CopilotSummarizeRequest,
)
from app.services.alert_service import log_activity
from app.services.copilot_service import (
    ROLE_SCOPE_MAP,
    answer_copilot_query,
    build_copilot_decision_report,
    generate_copilot_decision_pdf,
    summarize_intervention_evidence,
)
from app.services.geospatial_service import compute_risk_prioritization_score

router = APIRouter(prefix="/api/copilot", tags=["AI Copilot & Decision Support"])


@router.post("/query", response_model=CopilotResponse)
def copilot_query(
    payload: CopilotQueryRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = answer_copilot_query(
        db=db,
        current_user=current_user,
        question=payload.question,
        intervention_id=payload.intervention_id,
        use_gemini=payload.use_gemini,
    )
    log_activity(
        db,
        action="copilot_query_executed",
        entity_type="copilot",
        entity_id=result.intent,
        user_id=current_user.id,
        details={"role": current_user.role, "llm_provider": result.llm_provider},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return result


@router.post("/summarize", response_model=CopilotResponse)
def copilot_summarize_evidence(
    payload: CopilotSummarizeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = summarize_intervention_evidence(
        db=db,
        current_user=current_user,
        intervention_id=payload.intervention_id,
        use_gemini=payload.use_gemini,
    )
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")
    return res


@router.get("/priorities")
def copilot_maintenance_priorities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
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
    items = []
    for item in interventions:
        latest_insp = item.inspections[0] if item.inspections else None
        open_alerts = sum(1 for a in item.alerts if a.status != "resolved")
        scored = compute_risk_prioritization_score(item, latest_insp, open_alerts)
        if current_user.role == "maintenance":
            assigned_to_me = any(a.assigned_to_id == current_user.id and a.status != "resolved" for a in item.alerts)
            scored["assigned_to_current_user"] = assigned_to_me
        items.append(scored)

    if current_user.role == "maintenance":
        items.sort(key=lambda x: (0 if x.get("assigned_to_current_user") else 1, -x["priority_score"]))
    else:
        items.sort(key=lambda x: x["priority_score"], reverse=True)

    return {
        "role": current_user.role,
        "role_scope": ROLE_SCOPE_MAP.get(current_user.role, ROLE_SCOPE_MAP["evaluator"]),
        "priorities": items,
    }


@router.get("/report/{intervention_id}", response_model=CopilotDecisionReport)
def copilot_decision_report(
    intervention_id: int,
    use_gemini: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rep = build_copilot_decision_report(db, current_user, intervention_id, use_gemini=use_gemini)
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")
    return rep


@router.get("/report/{intervention_id}/pdf")
def copilot_decision_report_pdf(
    intervention_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rep = build_copilot_decision_report(db, current_user, intervention_id, use_gemini=False)
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")
    pdf_bytes = generate_copilot_decision_pdf(rep)
    filename = f"FIXTRACE_Copilot_Brief_{rep.intervention_details['code']}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/actions/escalate", status_code=status.HTTP_201_CREATED)
def copilot_human_approved_escalation(
    intervention_id: int,
    reason: Optional[str] = None,
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector")),
):
    """Explicit human-authorized escalation from a Copilot recommendation into a MaintenanceAlert."""
    intervention = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")

    alert = MaintenanceAlert(
        intervention_id=intervention.id,
        alert_type="human_copilot_escalation",
        severity="high",
        status="open",
        title=f"Human-Approved Copilot Escalation: {intervention.code}",
        description=reason or "Authorized officer escalated Copilot prioritization finding for field verification.",
        recommendation="Verify physical condition on site and upload evidence before closure.",
        is_demo=intervention.is_demo,
    )
    db.add(alert)
    db.flush()
    log_activity(
        db,
        action="copilot_human_escalation_approved",
        entity_type="maintenance_alert",
        entity_id=str(alert.id),
        user_id=current_user.id,
        details={"intervention": intervention.code, "approved_by_role": current_user.role},
        ip_address=request.client.host if request and request.client else None,
    )
    db.commit()
    db.refresh(alert)
    return {
        "alert_id": alert.id,
        "intervention_code": intervention.code,
        "approved_by": current_user.full_name,
        "status": alert.status,
    }
