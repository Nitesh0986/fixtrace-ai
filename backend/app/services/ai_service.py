import base64
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
import httpx

from app.core.config import get_settings
from app.services.vision_service import INDIAN_INFRASTRUCTURE_PROFILES, detector_singleton
from app.services.comparison_service import compare_before_after_images

logger = logging.getLogger("fixtrace.ai")


def _call_gemini_vision(
    after_path: str,
    expected_infrastructure: str,
    detections: List[Dict[str, Any]],
    before_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Optional Gemini multimodal scene interpretation when GEMINI_API_KEY is configured."""
    settings = get_settings()
    if not settings.GEMINI_API_KEY:
        return None

    try:
        parts: List[Dict[str, Any]] = [
            {
                "text": (
                    "You are a road-safety infrastructure inspection assistant. "
                    f"Expected intervention infrastructure: '{expected_infrastructure}'. "
                    f"Local CV detections: {json.dumps(detections)}. "
                    "Respond ONLY with valid JSON containing keys: "
                    "visual_observation (string), condition_assessment (one of: good, fair, deteriorated, damaged, uncertain), "
                    "limitations (array of strings), recommendation (string). "
                    "Do NOT claim road safety compliance or invent measurements not visible."
                )
            }
        ]

        for label, img_path in [("AFTER", after_path), ("BEFORE", before_path)]:
            if img_path and Path(img_path).exists():
                raw = Path(img_path).read_bytes()
                mime = "image/png" if img_path.lower().endswith(".png") else "image/jpeg"
                parts.append({"text": f"{label} photograph:"})
                parts.append(
                    {
                        "inline_data": {
                            "mime_type": mime,
                            "data": base64.b64encode(raw).decode("utf-8"),
                        }
                    }
                )

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
        }
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
    except Exception as exc:
        logger.warning("Gemini Vision call failed; continuing with local CV pipeline: %s", exc)
        return None


def run_verification_pipeline(
    after_path: str,
    expected_infrastructure: str,
    before_path: Optional[str] = None,
    use_gemini: bool = True,
) -> Dict[str, Any]:
    """
    Execute the complete modular verification pipeline:
    1. Local CV object/feature detection on after-image (and before-image if provided).
    2. Before-after comparison if before_path is available.
    3. Optional Gemini Vision multimodal interpretation.
    4. Responsible AI uncertainty analysis & human review decision.
    """
    after_result = detector_singleton.inspect_image(after_path, expected_infrastructure)
    after_detections = after_result["detections"]
    quality = after_result["image_quality"]

    comparison_summary: Optional[Dict[str, Any]] = None
    if before_path and Path(before_path).exists():
        before_result = detector_singleton.inspect_image(before_path, expected_infrastructure)
        comparison_summary = compare_before_after_images(
            before_path=before_path,
            after_path=after_path,
            before_detections=before_result["detections"],
            after_detections=after_detections,
            expected_infrastructure=expected_infrastructure,
        )

    # Match target infrastructure in detections
    target_aliases = {expected_infrastructure}
    if expected_infrastructure in ("speed_limit_sign", "warning_sign", "chevron_sign"):
        target_aliases.add("traffic_sign")

    matching = [d for d in after_detections if d.get("object") in target_aliases]
    uncertainty_flags: List[str] = []

    for issue in quality.get("quality_issues", []):
        uncertainty_flags.append(f"image_quality:{issue}")
        if issue == "low_illumination":
            uncertainty_flags.append("night_time_or_low_illumination_environment")
        if issue == "low_scene_contrast":
            uncertainty_flags.append("severe_occlusion_or_low_scene_contrast")

    if expected_infrastructure not in INDIAN_INFRASTRUCTURE_PROFILES:
        uncertainty_flags.append("unsupported_infrastructure_class")

    model_status = detector_singleton.get_model_status()

    # Determine verification status and confidence strictly from CV evidence
    if matching:
        top_det = max(matching, key=lambda d: d["confidence"])
        confidence_score = float(top_det["confidence"])
        detected_condition = top_det.get("visible_condition", "fair")

        if detected_condition == "damaged":
            verification_status = "damaged"
            overall_condition = "damaged"
        elif detected_condition == "deteriorated":
            verification_status = "partially_verified"
            overall_condition = "deteriorated"
        elif confidence_score >= 0.65 and not quality.get("quality_issues"):
            verification_status = "verified_visually"
            overall_condition = detected_condition if detected_condition != "detected_by_yolo" else "good"
        else:
            verification_status = "partially_verified"
            overall_condition = detected_condition if detected_condition != "detected_by_yolo" else "fair"
    else:
        # Infrastructure not confidently detected by CV
        confidence_score = 0.0
        if quality.get("quality_issues"):
            verification_status = "requires_human_inspection"
            overall_condition = "unknown"
            uncertainty_flags.append("poor_image_conditions_prevent_reliable_detection")
        else:
            verification_status = "not_detected"
            overall_condition = "missing_or_unrecognized"
            uncertainty_flags.append("target_infrastructure_not_detected_in_frame")

    # Responsible AI rule: General CV models / OpenCV heuristics cannot certify IRC compliance,
    # sign legend accuracy, retroreflectivity, or structural anchoring automatically.
    if not model_status["validated_on_real_indian_roads"]:
        uncertainty_flags.append("unvalidated_model_version_not_field_verified")
    if not after_result.get("has_custom_indian_model", False):
        uncertainty_flags.append(
            "unfamiliar_road_environment_using_opencv_heuristics_fallback"
        )
    uncertainty_flags.append(
        "automated_cv_cannot_certify_engineering_standards_or_retroreflectivity"
    )
    if comparison_summary and not comparison_summary.get("viewpoint_aligned", True):
        uncertainty_flags.append("before_after_camera_viewpoint_mismatch")

    requires_human_review = (
        verification_status != "verified_visually"
        or confidence_score < 0.72
        or len(quality.get("quality_issues", [])) > 0
        or expected_infrastructure not in INDIAN_INFRASTRUCTURE_PROFILES
        or expected_infrastructure in ("crash_barrier", "rumble_strips", "streetlight")
    )

    gemini_notes = None
    gemini_used = False
    if use_gemini:
        gemini_notes = _call_gemini_vision(
            after_path=after_path,
            expected_infrastructure=expected_infrastructure,
            detections=after_detections,
            before_path=before_path,
        )
        if gemini_notes:
            gemini_used = True

    # Build transparent explanation
    infra_label = expected_infrastructure.replace("_", " ")
    if matching:
        explanation = (
            f"Computer vision pipeline ({after_result['model_name']}) detected {len(matching)} "
            f"candidate region(s) matching {infra_label} with peak confidence {confidence_score:.2f} "
            f"and estimated visible condition '{overall_condition}'."
        )
    else:
        explanation = (
            f"Computer vision pipeline ({after_result['model_name']}) did not detect reliable visual "
            f"features for {infra_label} in the uploaded photograph."
        )

    if comparison_summary:
        explanation += f" Before-after comparison: {comparison_summary['summary']}"

    if gemini_notes and gemini_notes.get("visual_observation"):
        explanation += f" Multimodal AI note: {gemini_notes['visual_observation']}"

    if verification_status == "damaged":
        recommended_action = (
            f"Dispatch maintenance team to inspect and repair damaged {infra_label}; "
            "create or escalate maintenance alert."
        )
    elif verification_status == "not_detected":
        recommended_action = (
            f"Human field verification required: capture a clearer close-range photograph or confirm "
            f"whether {infra_label} installation was completed."
        )
    elif requires_human_review:
        recommended_action = (
            f"Human authority review recommended to confirm IRC placement, visibility, and structural "
            f"compliance for {infra_label}. Do not auto-certify safety from image alone."
        )
    else:
        recommended_action = (
            f"Visual presence of {infra_label} confirmed. Schedule routine follow-up inspection "
            "and human sign-off."
        )

    return {
        "model_name": after_result["model_name"],
        "model_version": after_result["model_version"],
        "model_source": model_status["model_source"],
        "dataset_validation_status": model_status["dataset_validation_status"],
        "validated_on_real_indian_roads": model_status["validated_on_real_indian_roads"],
        "detection_paradigm": after_result.get("detection_paradigm", "opencv_heuristic_localization"),
        "infrastructure_standard_ref": after_result.get("infrastructure_standard_ref"),
        "gemini_used": gemini_used,
        "expected_infrastructure": expected_infrastructure,
        "detected_objects": after_detections,
        "verification_status": verification_status,
        "overall_condition": overall_condition,
        "confidence_score": round(confidence_score, 3),
        "uncertainty_flags": uncertainty_flags,
        "explanation": explanation,
        "recommended_action": recommended_action,
        "comparison_summary": comparison_summary,
        "requires_human_review": requires_human_review,
        "image_quality": quality,
    }
