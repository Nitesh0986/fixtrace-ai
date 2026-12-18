from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.evidence import AIVerification, EvidenceFile
from app.models.intervention import Intervention
from app.models.user import User
from app.schemas.evidence import (
    AIVerificationOut,
    HumanReviewRequest,
    VerificationAnalyzeRequest,
    VerificationCompareRequest,
)
from app.services.ai_service import run_verification_pipeline
from app.services.alert_service import log_activity
from app.services.comparison_service import compare_before_after_images
from app.services.vision_service import detector_singleton
from app.utils.file_validation import resolve_evidence_local_path

router = APIRouter(prefix="/api/verification", tags=["AI Verification"])


def _build_verification_layers(v: AIVerification) -> dict:
    effective_status = v.human_override_status or v.verification_status
    return {
        "implementation_verification": effective_status.replace("_", " "),
        "condition_estimation": f"{v.overall_condition} (visual estimation only; not structural measurement)",
        "functional_verification": "not_established_by_imagery (requires retroreflectometer, illumination lux check, or physical inspection)",
        "safety_effectiveness": "requires_controlled_speed_or_crash_study (visual detection never certifies road safety)",
    }


def _serialize_verification(v: AIVerification) -> AIVerificationOut:
    status_info = detector_singleton.get_model_status()
    after_ev = v.after_evidence
    return AIVerificationOut(
        id=v.id,
        intervention_id=v.intervention_id,
        intervention_code=v.intervention.code if v.intervention else None,
        before_evidence_id=v.before_evidence_id,
        after_evidence_id=v.after_evidence_id,
        model_name=v.model_name,
        model_version=v.model_version,
        model_source=status_info["model_source"],
        dataset_validation_status=status_info["dataset_validation_status"],
        validated_on_real_indian_roads=status_info["validated_on_real_indian_roads"],
        gemini_used=v.gemini_used,
        expected_infrastructure=v.expected_infrastructure,
        detected_objects=v.detected_objects or [],
        verification_status=v.verification_status,
        overall_condition=v.overall_condition,
        confidence_score=v.confidence_score,
        uncertainty_flags=v.uncertainty_flags or [],
        explanation=v.explanation,
        recommended_action=v.recommended_action,
        comparison_summary=v.comparison_summary,
        requires_human_review=v.requires_human_review,
        human_reviewed_by_id=v.human_reviewed_by_id,
        human_reviewed_by_name=v.reviewed_by.full_name if v.reviewed_by else None,
        human_override_status=v.human_override_status,
        human_review_notes=v.human_review_notes,
        reviewed_at=v.reviewed_at,
        evidence_sha256=after_ev.sha256_hash if after_ev else None,
        evidence_source=after_ev.evidence_source if after_ev else None,
        evidence_quality_status=after_ev.image_quality_status if after_ev else None,
        exif_gps_latitude=after_ev.exif_gps_latitude if after_ev else None,
        exif_gps_longitude=after_ev.exif_gps_longitude if after_ev else None,
        gps_trust_note=after_ev.gps_trust_note if after_ev else None,
        verification_layers=_build_verification_layers(v),
        is_demo=v.is_demo,
        created_at=v.created_at,
    )


@router.post("/analyze", response_model=AIVerificationOut, status_code=status.HTTP_201_CREATED)
def analyze_evidence(
    payload: VerificationAnalyzeRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector", "maintenance")),
):
    intervention = db.query(Intervention).filter(Intervention.id == payload.intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")

    after_ev = db.query(EvidenceFile).filter(EvidenceFile.id == payload.after_evidence_id).first()
    if not after_ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="After evidence image not found.")

    before_ev = None
    if payload.before_evidence_id:
        before_ev = db.query(EvidenceFile).filter(EvidenceFile.id == payload.before_evidence_id).first()
    else:
        before_ev = (
            db.query(EvidenceFile)
            .filter(EvidenceFile.intervention_id == intervention.id, EvidenceFile.file_type == "before")
            .order_by(desc(EvidenceFile.created_at))
            .first()
        )

    try:
        with resolve_evidence_local_path(after_ev.storage_path, after_ev.public_url) as after_local:
            if before_ev:
                with resolve_evidence_local_path(before_ev.storage_path, before_ev.public_url) as before_local:
                    result = run_verification_pipeline(
                        after_path=after_local,
                        expected_infrastructure=intervention.intervention_type,
                        before_path=before_local,
                        use_gemini=payload.use_gemini,
                    )
            else:
                result = run_verification_pipeline(
                    after_path=after_local,
                    expected_infrastructure=intervention.intervention_type,
                    before_path=None,
                    use_gemini=payload.use_gemini,
                )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI verification pipeline error: {exc}",
        )

    record = AIVerification(
        intervention_id=intervention.id,
        before_evidence_id=before_ev.id if before_ev else None,
        after_evidence_id=after_ev.id,
        model_name=result["model_name"],
        model_version=result["model_version"],
        gemini_used=result["gemini_used"],
        expected_infrastructure=result["expected_infrastructure"],
        detected_objects=result["detected_objects"],
        verification_status=result["verification_status"],
        overall_condition=result["overall_condition"],
        confidence_score=result["confidence_score"],
        uncertainty_flags=result["uncertainty_flags"],
        explanation=result["explanation"],
        recommended_action=result["recommended_action"],
        comparison_summary=result["comparison_summary"],
        requires_human_review=result["requires_human_review"],
        is_demo=intervention.is_demo,
    )
    db.add(record)

    # Update intervention verification status (never auto-close without human sign-off)
    intervention.verification_status = result["verification_status"]
    if intervention.status == "planned" or intervention.status == "in_progress":
        intervention.status = "implemented" if result["verification_status"] == "verified_visually" else "under_inspection"

    db.flush()
    log_activity(
        db,
        action="ai_verification_executed",
        entity_type="ai_verification",
        entity_id=str(record.id),
        user_id=current_user.id,
        details={
            "intervention": intervention.code,
            "status": record.verification_status,
            "confidence": record.confidence_score,
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(record)
    return _serialize_verification(record)


@router.post("/compare")
def compare_evidence(
    payload: VerificationCompareRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector", "maintenance")),
):
    intervention = db.query(Intervention).filter(Intervention.id == payload.intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")

    before_ev = db.query(EvidenceFile).filter(EvidenceFile.id == payload.before_evidence_id).first()
    after_ev = db.query(EvidenceFile).filter(EvidenceFile.id == payload.after_evidence_id).first()
    if not before_ev or not after_ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Both before and after evidence files are required.")

    with (
        resolve_evidence_local_path(before_ev.storage_path, before_ev.public_url) as before_local,
        resolve_evidence_local_path(after_ev.storage_path, after_ev.public_url) as after_local,
    ):
        before_res = detector_singleton.inspect_image(before_local, intervention.intervention_type)
        after_res = detector_singleton.inspect_image(after_local, intervention.intervention_type)
        comparison = compare_before_after_images(
            before_path=before_local,
            after_path=after_local,
            before_detections=before_res["detections"],
            after_detections=after_res["detections"],
            expected_infrastructure=intervention.intervention_type,
        )
    return {
        "intervention_id": intervention.id,
        "intervention_code": intervention.code,
        "before_detections": before_res["detections"],
        "after_detections": after_res["detections"],
        "comparison": comparison,
    }


@router.get("/model-status")
def get_ai_model_status():
    return detector_singleton.get_model_status()


@router.get("/intervention/{intervention_id}", response_model=List[AIVerificationOut])
def list_verifications_for_intervention(intervention_id: int, db: Session = Depends(get_db)):
    records = (
        db.query(AIVerification)
        .filter(AIVerification.intervention_id == intervention_id)
        .order_by(desc(AIVerification.created_at))
        .all()
    )
    return [_serialize_verification(r) for r in records]


@router.get("/{verification_id}", response_model=AIVerificationOut)
def get_verification(verification_id: int, db: Session = Depends(get_db)):
    record = db.query(AIVerification).filter(AIVerification.id == verification_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification record not found.")
    return _serialize_verification(record)


@router.post("/{verification_id}/review", response_model=AIVerificationOut)
def human_review_override(
    verification_id: int,
    payload: HumanReviewRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector")),
):
    allowed_statuses = {
        "verified_visually",
        "partially_verified",
        "not_detected",
        "damaged",
        "requires_human_inspection",
    }
    if payload.override_status not in allowed_statuses:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid override verification status.")

    record = db.query(AIVerification).filter(AIVerification.id == verification_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification record not found.")

    record.human_reviewed_by_id = current_user.id
    record.human_override_status = payload.override_status
    record.human_review_notes = payload.review_notes
    record.reviewed_at = datetime.now(timezone.utc)
    record.requires_human_review = False

    if record.intervention:
        record.intervention.verification_status = payload.override_status
        if payload.override_status == "damaged":
            record.intervention.status = "maintenance_required"

    log_activity(
        db,
        action="human_verification_review",
        entity_type="ai_verification",
        entity_id=str(record.id),
        user_id=current_user.id,
        details={"override_status": payload.override_status, "notes": payload.review_notes},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(record)
    return _serialize_verification(record)
