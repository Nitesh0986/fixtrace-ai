"""
FIXTRACE Demo Environment Reset & Verification Script.
Resets the local SQLite database, cleans temporary uploads, re-seeds all 12 DEMO DATA
interventions (Scenarios A, B, C), and generates SCENARIO_C_low_light_blur.jpg.
"""
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.seed_demo import _render_scene_pair, seed_demo_data  # noqa: E402
import app.models  # noqa: F401, E402


def reset_demo_environment() -> None:
    db_file = BACKEND_DIR / "fixtrace.db"
    if db_file.exists():
        db_file.unlink()

    uploads_dir = BACKEND_DIR / "uploads"
    if uploads_dir.exists():
        for p in uploads_dir.iterdir():
            if p.name != ".gitkeep" and p.is_file():
                p.unlink()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()

    # Generate dedicated Scenario C (poor illumination + motion blur + occlusion) sample image
    demo_imgs = ROOT / "demo" / "sample-data" / "images"
    demo_imgs.mkdir(parents=True, exist_ok=True)
    base = _render_scene_pair("speed_limit_sign", "after")
    dark = np.clip(base.astype(np.float32) * 0.18, 0, 255).astype(np.uint8)
    blur = cv2.GaussianBlur(dark, (21, 21), 7.0)
    h, w = blur.shape[:2]
    cv2.rectangle(blur, (int(w * 0.50), int(h * 0.15)), (int(w * 0.90), int(h * 0.70)), (18, 28, 18), -1)
    scen_c_path = demo_imgs / "SCENARIO_C_low_light_blur.jpg"
    cv2.imwrite(str(scen_c_path), blur, [cv2.IMWRITE_JPEG_QUALITY, 90])

    print("FIXTRACE demo environment reset cleanly.")
    print(f"- Seeded DB: {db_file}")
    print(f"- Scenario A/B/C images ready in: {demo_imgs}")


if __name__ == "__main__":
    reset_demo_environment()
