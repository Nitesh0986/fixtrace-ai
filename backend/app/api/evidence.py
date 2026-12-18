from datetime import datetime
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models.evidence import EvidenceFile
from app.models.intervention import Intervention
from app.models.user import User
from app.schemas.evidence import EvidenceFileOut
from app.services.alert_service import log_activity
from app.utils.file_validation import validate_and_save_image

router = APIRouter(tags=["Evidence"])


def _serialize_evidence(ev: EvidenceFile) -> EvidenceFileOut:
    return EvidenceFileOut(
        id=ev.id,
        intervention_id=ev.intervention_id,
        file_type=ev.file_type,
        original_filename=ev.original_filename,
        stored_filename=ev.stored_filename,
        public_url=ev.public_url,
        content_type=ev.content_type,
        file_size_bytes=ev.file_size_bytes,
        sha256_hash=ev.sha256_hash,
        width=ev.width,
        height=ev.height,
        evidence_source=ev.evidence_source,
        captured_at=ev.captured_at,
        exif_gps_latitude=ev.exif_gps_latitude,
        exif_gps_longitude=ev.exif_gps_longitude,
        exif_gps_present=ev.exif_gps_present,
        gps_trust_note=ev.gps_trust_note,
        reported_latitude=ev.reported_latitude,
        reported_longitude=ev.reported_longitude,
        image_quality_status=ev.image_quality_status,
        weather_condition=ev.weather_condition,
        lighting_condition=ev.lighting_condition,
        privacy_note=ev.privacy_note,
        uploaded_by_id=ev.uploaded_by_id,
        uploaded_by_name=ev.uploaded_by.full_name if ev.uploaded_by else "System",
        is_demo=ev.is_demo,
        created_at=ev.created_at,
    )


@router.post("/api/evidence/upload", response_model=EvidenceFileOut, status_code=status.HTTP_201_CREATED)
async def upload_evidence(
    request: Request,
    intervention_id: int = Form(...),
    file_type: str = Form("after"),
    evidence_source: str = Form("field_camera"),
    captured_at: Optional[str] = Form(None),
    reported_latitude: Optional[float] = Form(None),
    reported_longitude: Optional[float] = Form(None),
    weather_condition: Optional[str] = Form(None),
    lighting_condition: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "authority", "inspector", "maintenance")),
):
    if file_type not in ("before", "after", "inspection"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="file_type must be 'before', 'after', or 'inspection'.",
        )

    intervention = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intervention not found.")

    saved = await validate_and_save_image(file, intervention.code, file_type)

    parsed_captured_at = saved.get("exif_captured_at")
    if captured_at:
        try:
            parsed_captured_at = datetime.fromisoformat(captured_at.replace("Z", "+00:00"))
        except ValueError:
            parsed_captured_at = saved.get("exif_captured_at")

    ev = EvidenceFile(
        intervention_id=intervention.id,
        file_type=file_type,
        original_filename=saved["original_filename"],
        stored_filename=saved["stored_filename"],
        storage_path=saved["storage_path"],
        public_url=saved["public_url"],
        content_type=saved["content_type"],
        file_size_bytes=saved["file_size_bytes"],
        sha256_hash=saved["sha256_hash"],
        width=saved["width"],
        height=saved["height"],
        evidence_source=evidence_source or "field_camera",
        captured_at=parsed_captured_at,
        exif_gps_latitude=saved.get("exif_gps_latitude"),
        exif_gps_longitude=saved.get("exif_gps_longitude"),
        exif_gps_present=bool(saved.get("exif_gps_present")),
        reported_latitude=reported_latitude,
        reported_longitude=reported_longitude,
        image_quality_status=saved.get("image_quality_status") or "unassessed",
        weather_condition=weather_condition,
        lighting_condition=lighting_condition,
        uploaded_by_id=current_user.id,
        is_demo=intervention.is_demo,
    )
    db.add(ev)
    db.flush()

    if file_type == "before":
        intervention.before_image_url = ev.public_url
    elif file_type == "after":
        intervention.after_image_url = ev.public_url

    log_activity(
        db,
        action="evidence_uploaded",
        entity_type="evidence_file",
        entity_id=str(ev.id),
        user_id=current_user.id,
        details={"intervention": intervention.code, "file_type": file_type, "filename": ev.original_filename},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(ev)
    return _serialize_evidence(ev)


@router.get("/api/evidence", response_model=List[EvidenceFileOut])
def list_evidence(intervention_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    q = db.query(EvidenceFile)
    if intervention_id is not None:
        q = q.filter(EvidenceFile.intervention_id == intervention_id)
    return [_serialize_evidence(e) for e in q.order_by(desc(EvidenceFile.created_at)).all()]


@router.get("/api/evidence/{evidence_id}", response_model=EvidenceFileOut)
def get_evidence(evidence_id: int, db: Session = Depends(get_db)):
    ev = db.query(EvidenceFile).filter(EvidenceFile.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence file not found.")
    return _serialize_evidence(ev)


@router.get("/api/uploads/{filename}")
def serve_uploaded_image(filename: str):
    settings = get_settings()
    safe_name = Path(filename).name
    if not safe_name or safe_name != filename or safe_name.startswith("."):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename.")
    base_dir = settings.upload_path.resolve()
    file_path = (base_dir / safe_name).resolve()
    if not file_path.is_relative_to(base_dir) or not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded image not found.")
    return FileResponse(str(file_path))
