from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import tempfile
import uuid
from io import BytesIO
from pathlib import Path
from typing import Iterator, Optional, Tuple

import cv2
import httpx
import numpy as np
from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError, ExifTags

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png"}


def _dms_to_decimal(dms, ref: str) -> Optional[float]:
    try:
        vals = [float(x[0]) / float(x[1]) if isinstance(x, tuple) else float(x) for x in dms]
        if len(vals) != 3:
            return None
        deg = vals[0] + vals[1] / 60.0 + vals[2] / 3600.0
        if str(ref).upper() in ("S", "W"):
            deg = -deg
        return round(deg, 6)
    except Exception:
        return None


def _extract_untrusted_exif_metadata(img: Image.Image) -> Tuple[Optional[float], Optional[float], Optional[datetime]]:
    """
    Read GPS coordinates and DateTimeOriginal from client EXIF before stripping.
    EXIF values are client-supplied and NEVER treated as cryptographically verified.
    """
    exif_lat: Optional[float] = None
    exif_lon: Optional[float] = None
    exif_dt: Optional[datetime] = None
    try:
        exif = img.getexif()
        if not exif:
            return None, None, None
        tag_map = {ExifTags.TAGS.get(k, k): v for k, v in exif.items()}
        dt_str = tag_map.get("DateTimeOriginal") or tag_map.get("DateTime")
        if isinstance(dt_str, str):
            try:
                exif_dt = datetime.strptime(dt_str.strip(), "%Y:%m:%d %H:%M:%S").replace(tzinfo=timezone.utc)
            except ValueError:
                exif_dt = None

        gps_ifd = exif.get_ifd(0x8825) if hasattr(exif, "get_ifd") else None
        if gps_ifd:
            gps = {ExifTags.GPSTAGS.get(k, k): v for k, v in gps_ifd.items()}
            if "GPSLatitude" in gps and "GPSLatitudeRef" in gps:
                exif_lat = _dms_to_decimal(gps["GPSLatitude"], gps["GPSLatitudeRef"])
            if "GPSLongitude" in gps and "GPSLongitudeRef" in gps:
                exif_lon = _dms_to_decimal(gps["GPSLongitude"], gps["GPSLongitudeRef"])
    except Exception:
        return None, None, None
    return exif_lat, exif_lon, exif_dt


def _assess_image_quality(pil_img: Image.Image) -> str:
    """Assess image sharpness (Laplacian variance) and brightness (mean luma)."""
    try:
        rgb = np.array(pil_img.convert("RGB"))
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        brightness = float(np.mean(gray))
        sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if brightness < 55.0:
            return "low_light"
        if brightness > 225.0:
            return "overexposed"
        if sharpness < 45.0:
            return "blurry"
        return "adequate"
    except Exception:
        return "unassessed"


async def validate_and_save_image(
    file: UploadFile,
    intervention_code: str,
    file_type: str,
) -> dict:
    settings = get_settings()

    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must have a valid filename.",
        )

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed formats: JPG, JPEG, PNG.",
        )

    content_type = (file.content_type or "").lower()
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type '{content_type}'. Allowed: image/jpeg, image/png.",
        )

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    # Verify actual image integrity, capture untrusted EXIF summary, and strip EXIF metadata for privacy
    try:
        img = Image.open(BytesIO(raw_bytes))
        img.verify()
        img = Image.open(BytesIO(raw_bytes))
        exif_lat, exif_lon, exif_dt = _extract_untrusted_exif_metadata(img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        width, height = img.size
        image_quality_status = _assess_image_quality(img)
    except (UnidentifiedImageError, Exception) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Corrupted or invalid image file: {exc}",
        )

    # Re-encode without EXIF metadata (privacy-conscious handling)
    clean_buffer = BytesIO()
    save_format = "PNG" if ext == ".png" else "JPEG"
    if save_format == "JPEG" and img.mode == "RGBA":
        img = img.convert("RGB")
    img.save(clean_buffer, format=save_format, quality=92)
    clean_bytes = clean_buffer.getvalue()

    sha256_hash = hashlib.sha256(clean_bytes).hexdigest()
    unique_id = uuid.uuid4().hex[:10]
    safe_code = intervention_code.replace(" ", "_").upper()
    stored_filename = f"{safe_code}_{file_type}_{unique_id}{ext}"

    storage_path = ""
    public_url = ""

    if (
        settings.STORAGE_BACKEND == "cloudinary"
        and settings.CLOUDINARY_CLOUD_NAME
        and settings.CLOUDINARY_API_KEY
        and settings.CLOUDINARY_API_SECRET
    ):
        import cloudinary
        import cloudinary.uploader

        cloudinary.config(
            cloud_name=settings.CLOUDINARY_CLOUD_NAME,
            api_key=settings.CLOUDINARY_API_KEY,
            api_secret=settings.CLOUDINARY_API_SECRET,
        )
        res = cloudinary.uploader.upload(
            clean_bytes,
            public_id=f"fixtrace/{stored_filename}",
            resource_type="image",
        )
        storage_path = res.get("public_id", stored_filename)
        public_url = res.get("secure_url", "")
    else:
        dest = settings.upload_path / stored_filename
        dest.write_bytes(clean_bytes)
        storage_path = str(dest)
        public_url = f"/api/uploads/{stored_filename}"

    return {
        "original_filename": file.filename,
        "stored_filename": stored_filename,
        "storage_path": storage_path,
        "public_url": public_url,
        "content_type": "image/png" if save_format == "PNG" else "image/jpeg",
        "file_size_bytes": len(clean_bytes),
        "sha256_hash": sha256_hash,
        "width": width,
        "height": height,
        "exif_gps_latitude": exif_lat,
        "exif_gps_longitude": exif_lon,
        "exif_gps_present": exif_lat is not None and exif_lon is not None,
        "exif_captured_at": exif_dt,
        "image_quality_status": image_quality_status,
    }


@contextmanager
def resolve_evidence_local_path(storage_path: str, public_url: Optional[str] = None) -> Iterator[str]:
    """Yield a readable local filesystem path for an evidence image (local disk or remote HTTPS storage)."""
    local = Path(storage_path)
    if local.exists():
        yield str(local)
        return

    if public_url and (public_url.startswith("https://") or public_url.startswith("http://")):
        suffix = Path(public_url.split("?")[0]).suffix or ".jpg"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
            with httpx.Client(timeout=15.0) as client:
                resp = client.get(public_url)
                resp.raise_for_status()
                tmp.write(resp.content)
                tmp.flush()
            yield tmp.name
        return

    raise FileNotFoundError(f"Evidence file not found locally or via remote URL: {storage_path}")
