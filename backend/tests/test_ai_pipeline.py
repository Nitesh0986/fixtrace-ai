from pathlib import Path
import cv2
import numpy as np
import pytest

from app.seed_demo import _render_scene_pair
from app.services.ai_service import run_verification_pipeline


@pytest.mark.parametrize(
    "infra_type",
    [
        "speed_limit_sign",
        "warning_sign",
        "chevron_sign",
        "pedestrian_crossing",
        "rumble_strips",
        "road_markings",
        "crash_barrier",
        "streetlight",
    ],
)
def test_ai_pipeline_detects_all_8_priority_infrastructure_types(tmp_path: Path, infra_type: str):
    after_img = _render_scene_pair(infra_type, "after")
    after_file = tmp_path / f"{infra_type}_after.jpg"
    cv2.imwrite(str(after_file), after_img)

    before_img = _render_scene_pair(infra_type, "before")
    before_file = tmp_path / f"{infra_type}_before.jpg"
    cv2.imwrite(str(before_file), before_img)

    res = run_verification_pipeline(
        after_path=str(after_file),
        expected_infrastructure=infra_type,
        before_path=str(before_file),
        use_gemini=False,
    )

    assert res["expected_infrastructure"] == infra_type
    assert res["verification_status"] in ("verified_visually", "partially_verified")
    assert res["confidence_score"] > 0.35
    assert res["comparison_summary"] is not None
    assert len(res["uncertainty_flags"]) >= 1  # Responsible AI uncertainty disclosure


def test_ai_pipeline_handles_dark_uncertain_image(tmp_path: Path):
    dark_img = np.full((480, 640, 3), 12, dtype=np.uint8)
    dark_file = tmp_path / "dark_blur.jpg"
    cv2.imwrite(str(dark_file), dark_img)

    res = run_verification_pipeline(
        after_path=str(dark_file),
        expected_infrastructure="speed_limit_sign",
        use_gemini=False,
    )
    assert res["verification_status"] == "requires_human_inspection"
    assert res["requires_human_review"] is True
    assert any("low_illumination" in f for f in res["uncertainty_flags"])


def test_ai_pipeline_gemini_failure_fallback(tmp_path: Path, monkeypatch):
    after_img = _render_scene_pair("speed_limit_sign", "after")
    after_file = tmp_path / "speed_after.jpg"
    cv2.imwrite(str(after_file), after_img)

    monkeypatch.setenv("GEMINI_API_KEY", "invalid-key-should-fallback")
    from app.core.config import get_settings
    get_settings.cache_clear()

    res = run_verification_pipeline(
        after_path=str(after_file),
        expected_infrastructure="speed_limit_sign",
        use_gemini=True,
    )
    get_settings.cache_clear()

    assert res["gemini_used"] is False
    assert res["verification_status"] in ("verified_visually", "partially_verified")
