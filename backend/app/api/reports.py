from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.models.alert import MaintenanceAlert
from app.models.intervention import Intervention
from app.services.report_service import (
    build_authority_summary_data,
    build_intervention_report_data,
    generate_authority_summary_pdf,
    generate_intervention_pdf,
)

router = APIRouter(prefix="/api/reports", tags=["Reports"])


def _load_intervention_full(db: Session, intervention_id: int) -> Intervention:
    item = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.responsible_authority),
            joinedload(Intervention.inspections),
            joinedload(Intervention.evidence_files),
            joinedload(Intervention.ai_verifications),
            joinedload(Intervention.alerts),
            joinedload(Intervention.effectiveness_measurements),
        )
        .filter(Intervention.id == intervention_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")
    return item


@router.get("/intervention/{intervention_id}")
def get_intervention_report(intervention_id: int, db: Session = Depends(get_db)):
    item = _load_intervention_full(db, intervention_id)
    return build_intervention_report_data(item)


@router.get("/export/{intervention_id}")
def export_intervention_pdf(intervention_id: int, db: Session = Depends(get_db)):
    settings = get_settings()
    item = _load_intervention_full(db, intervention_id)
    pdf_bytes = generate_intervention_pdf(item, settings.upload_path)
    filename = f"FIXTRACE_Report_{item.code}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/authority-summary")
def get_authority_summary_report(db: Session = Depends(get_db)):
    interventions = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.inspections),
            joinedload(Intervention.evidence_files),
            joinedload(Intervention.alerts),
            joinedload(Intervention.effectiveness_measurements),
        )
        .order_by(Intervention.id)
        .all()
    )
    alerts = db.query(MaintenanceAlert).options(joinedload(MaintenanceAlert.intervention)).all()
    return build_authority_summary_data(interventions, alerts)


@router.get("/export-summary")
def export_authority_summary_pdf(db: Session = Depends(get_db)):
    interventions = (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.inspections),
            joinedload(Intervention.evidence_files),
            joinedload(Intervention.alerts),
            joinedload(Intervention.effectiveness_measurements),
        )
        .order_by(Intervention.id)
        .all()
    )
    alerts = db.query(MaintenanceAlert).options(joinedload(MaintenanceAlert.intervention)).all()
    pdf_bytes = generate_authority_summary_pdf(interventions, alerts)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="FIXTRACE_Authority_Pilot_Summary.pdf"'},
    )
