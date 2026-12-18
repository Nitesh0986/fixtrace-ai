import hashlib
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Tuple

import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.alert import MaintenanceAlert
from app.models.effectiveness import EffectivenessMeasurement
from app.models.evidence import AIVerification, EvidenceFile
from app.models.inspection import Inspection
from app.models.intervention import Intervention, RoadLocation
from app.models.user import ActivityLog, Authority, User
from app.services.ai_service import run_verification_pipeline


def _draw_road_base(width: int = 800, height: int = 540, night: bool = False) -> np.ndarray:
    """Create a realistic synthetic highway/rural road scene backdrop."""
    img = np.zeros((height, width, 3), dtype=np.uint8)
    horizon = int(height * 0.42)

    # Sky
    if night:
        img[:horizon, :] = (28, 22, 18)
    else:
        for y in range(horizon):
            t = y / max(horizon, 1)
            img[y, :] = (int(215 - 40 * t), int(185 - 25 * t), int(145 - 15 * t))

    # Distant vegetation / terrain
    terrain_color = (22, 35, 24) if night else (58, 95, 62)
    img[horizon : horizon + 35, :] = terrain_color

    # Roadside gravel shoulder
    shoulder_color = (35, 38, 42) if night else (112, 118, 122)
    img[horizon + 35 :, :] = shoulder_color

    # Asphalt carriageway trapezoid
    road_pts = np.array(
        [
            [int(width * 0.34), horizon + 10],
            [int(width * 0.66), horizon + 10],
            [int(width * 0.94), height],
            [int(width * 0.06), height],
        ],
        dtype=np.int32,
    )
    asphalt = (38, 38, 42) if night else (68, 70, 74)
    cv2.fillPoly(img, [road_pts], asphalt)

    # Subtle asphalt texture noise
    rng = np.random.default_rng(42)
    noise = rng.integers(-8, 9, size=(height, width, 3), dtype=np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    # Dashed center line (unless obscured later)
    for idx in range(5):
        y1 = horizon + 45 + idx * 55
        y2 = y1 + 28
        if y2 < height:
            cv2.line(img, (width // 2, y1), (width // 2, y2), (210, 210, 210) if not night else (140, 140, 140), 4)

    return img


def _render_scene_pair(kind: str, variant: str) -> np.ndarray:
    """
    Render distinct before / after / deteriorated road safety scenes:
    kind: speed_limit_sign, warning_sign, chevron_sign, pedestrian_crossing,
          rumble_strips, road_markings, crash_barrier, streetlight
    variant: before, after, damaged
    """
    night = kind == "streetlight"
    img = _draw_road_base(night=night)
    h, w = img.shape[:2]
    horizon = int(h * 0.42)

    if kind == "speed_limit_sign":
        if variant == "after":
            # Steel post + crisp red-border circular speed limit 40 sign
            cv2.rectangle(img, (612, 190), (622, 415), (160, 165, 170), -1)
            cv2.circle(img, (617, 175), 52, (245, 245, 245), -1)
            cv2.circle(img, (617, 175), 52, (35, 35, 225), 11)
            cv2.putText(img, "40", (582, 190), cv2.FONT_HERSHEY_SIMPLEX, 1.35, (20, 20, 20), 4, cv2.LINE_AA)
        elif variant == "damaged":
            # Bent post, faded/cracked sign tilted
            cv2.line(img, (615, 415), (645, 210), (120, 120, 125), 7)
            cv2.circle(img, (648, 205), 44, (195, 195, 195), -1)
            cv2.circle(img, (648, 205), 44, (85, 85, 155), 6)
            cv2.line(img, (615, 180), (675, 230), (60, 60, 60), 3)

    elif kind == "warning_sign":
        if variant == "after":
            cv2.rectangle(img, (595, 210), (605, 410), (150, 155, 160), -1)
            tri = np.array([[600, 130], [545, 220], [655, 220]], np.int32)
            cv2.fillPoly(img, [tri], (245, 245, 245))
            cv2.polylines(img, [tri], True, (30, 30, 220), 9)
            cv2.putText(img, "!", (592, 203), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (25, 25, 25), 4)
        elif variant == "damaged":
            # Foliage / dirt obscuring faded sign
            cv2.rectangle(img, (595, 215), (605, 410), (110, 110, 115), -1)
            tri = np.array([[600, 145], [555, 220], [645, 220]], np.int32)
            cv2.fillPoly(img, [tri], (180, 185, 180))
            cv2.circle(img, (585, 185), 34, (45, 82, 42), -1)

    elif kind == "chevron_sign":
        if variant == "after":
            for idx, cx in enumerate([230, 400, 570]):
                y_top = 170 + idx * 12
                cv2.rectangle(img, (cx - 4, y_top + 60), (cx + 4, 340), (145, 150, 155), -1)
                cv2.rectangle(img, (cx - 32, y_top), (cx + 32, y_top + 72), (25, 200, 245), -1)
                cv2.rectangle(img, (cx - 32, y_top), (cx + 32, y_top + 72), (25, 25, 25), 3)
                pts = np.array([[cx - 12, y_top + 14], [cx + 12, y_top + 36], [cx - 12, y_top + 58]], np.int32)
                cv2.polylines(img, [pts], False, (20, 20, 20), 7)

    elif kind == "pedestrian_crossing":
        if variant == "after":
            for x in range(175, 635, 65):
                pts = np.array([[x, 340], [x + 36, 340], [x + 48, 465], [x - 6, 465]], np.int32)
                cv2.fillPoly(img, [pts], (242, 244, 246))
        elif variant == "damaged":
            for x in range(185, 615, 95):
                pts = np.array([[x, 355], [x + 26, 355], [x + 32, 445], [x, 445]], np.int32)
                cv2.fillPoly(img, [pts], (155, 158, 160))

    elif kind == "rumble_strips":
        if variant == "after":
            for row in range(6):
                y = 320 + row * 32
                x_pad = int((row / 6) * 90)
                cv2.rectangle(img, (190 - x_pad, y), (610 + x_pad, y + 12), (35, 215, 248), -1)
        elif variant == "damaged":
            for row in range(3):
                y = 350 + row * 48
                cv2.rectangle(img, (210, y), (560, y + 8), (90, 145, 165), -1)

    elif kind == "road_markings":
        if variant == "after":
            # Crisp edge lines & double yellow center line
            cv2.line(img, (280, horizon + 15), (90, h), (242, 244, 246), 8)
            cv2.line(img, (520, horizon + 15), (710, h), (242, 244, 246), 8)
            cv2.line(img, (395, horizon + 15), (395, h), (35, 210, 245), 5)
            cv2.line(img, (405, horizon + 15), (405, h), (35, 210, 245), 5)
        elif variant == "before":
            # Worn bare asphalt without edge lines
            cv2.line(img, (285, horizon + 20), (105, h), (95, 95, 98), 3)

    elif kind == "crash_barrier":
        if variant == "after":
            # Galvanized W-beam guardrail along right road edge
            for px in range(470, 770, 58):
                cv2.rectangle(img, (px, 275), (px + 10, 395), (120, 125, 130), -1)
            cv2.rectangle(img, (450, 290), (790, 316), (205, 210, 215), -1)
            cv2.line(img, (450, 303), (790, 303), (130, 135, 140), 4)
            cv2.rectangle(img, (450, 326), (790, 344), (190, 195, 200), -1)
        elif variant == "damaged":
            # Bent/broken guardrail section
            cv2.line(img, (450, 295), (600, 305), (170, 170, 175), 14)
            cv2.line(img, (605, 315), (760, 415), (140, 140, 145), 12)

    elif kind == "streetlight":
        if variant == "after":
            for sx, sy in [(180, 120), (620, 115)]:
                cv2.rectangle(img, (sx - 4, sy), (sx + 4, 385), (165, 170, 178), -1)
                cv2.line(img, (sx, sy), (sx + (55 if sx < 400 else -55), sy + 12), (180, 185, 190), 5)
                lx = sx + (55 if sx < 400 else -55)
                cv2.circle(img, (lx, sy + 18), 22, (245, 250, 255), -1)
                cv2.circle(img, (lx, sy + 18), 44, (140, 145, 155), 2)
        elif variant == "before":
            # Unlit dark pole only
            cv2.rectangle(img, (616, 125), (624, 385), (55, 58, 62), -1)

    return img


def _save_demo_image(filename: str, img: np.ndarray, upload_dir: Path, demo_img_dir: Path) -> Tuple[str, str, int, str, int, int]:
    demo_path = demo_img_dir / filename
    upload_path = upload_dir / filename
    cv2.imwrite(str(demo_path), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    shutil.copy2(demo_path, upload_path)
    raw = upload_path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    h, w = img.shape[:2]
    return str(upload_path), f"/api/uploads/{filename}", len(raw), sha, w, h


def _get_or_create_authority(db: Session, code: str, **kwargs) -> Authority:
    existing = db.query(Authority).filter(Authority.code == code).first()
    if existing:
        return existing
    obj = Authority(code=code, **kwargs)
    db.add(obj)
    db.flush()
    return obj


def _get_or_create_user(db: Session, email: str, **kwargs) -> User:
    existing = db.query(User).filter(User.email == email.lower()).first()
    if existing:
        return existing
    obj = User(email=email.lower(), **kwargs)
    db.add(obj)
    db.flush()
    return obj


def seed_demo_data(db: Session) -> None:
    """Idempotently seed authorities, demo users, 12 interventions (Scenarios A-F), evidence, CV verifications, inspections, alerts, and speed measurements."""
    if db.query(Intervention).filter(Intervention.is_demo.is_(True)).count() > 0:
        return

    settings = get_settings()
    upload_dir = settings.upload_path
    demo_img_dir = settings.upload_path.parent.parent / "demo" / "sample-data" / "images"
    demo_img_dir.mkdir(parents=True, exist_ok=True)

    # 1. Authorities
    auth_nhai = _get_or_create_authority(
        db,
        code="NHAI-TN",
        name="NHAI Tamil Nadu Safety Division",
        jurisdiction="National Highways",
        region="Chennai - Trichy Corridor",
        contact_email="safety-tn@nhai-demo.org",
    )
    auth_sh = _get_or_create_authority(
        db,
        code="TN-SH",
        name="Tamil Nadu State Highways Authority",
        jurisdiction="State Highways",
        region="Chengalpattu & Kanchipuram",
        contact_email="highways@tn-demo.org",
    )
    auth_rural = _get_or_create_authority(
        db,
        code="PMGSY-RRS",
        name="PMGSY Rural Road Safety Unit",
        jurisdiction="Rural Roads",
        region="Kancheepuram Rural Cluster",
        contact_email="rural-safety@pmgsy-demo.org",
    )

    # 2. Users (covering all 5 RBAC roles)
    u_admin = _get_or_create_user(
        db,
        email="admin@fixtrace.gov.in",
        full_name="Arjun Krishnan (System Admin)",
        hashed_password=hash_password("Fixtrace@2027"),
        role="admin",
        authority_id=auth_nhai.id,
    )
    u_auth = _get_or_create_user(
        db,
        email="authority@fixtrace.gov.in",
        full_name="Dr. Meera Sundaram (Road Safety Authority)",
        hashed_password=hash_password("Fixtrace@2027"),
        role="authority",
        authority_id=auth_nhai.id,
    )
    u_insp = _get_or_create_user(
        db,
        email="inspector@fixtrace.gov.in",
        full_name="Vikram Patel (Field Inspector)",
        hashed_password=hash_password("Fixtrace@2027"),
        role="inspector",
        authority_id=auth_sh.id,
    )
    u_maint = _get_or_create_user(
        db,
        email="maintenance@fixtrace.gov.in",
        full_name="Karthik Raja (Maintenance Officer)",
        hashed_password=hash_password("Fixtrace@2027"),
        role="maintenance",
        authority_id=auth_rural.id,
    )
    u_eval = _get_or_create_user(
        db,
        email="evaluator@fixtrace.gov.in",
        full_name="IITM Hackathon Evaluator (Read-Only)",
        hashed_password=hash_password("Fixtrace@2027"),
        role="evaluator",
        authority_id=None,
    )

    today = date.today()

    # 3. 12 Realistic Demo Road Interventions (covering Scenarios A-F + all 8 infrastructure types)
    specs = [
        {
            "code": "INT-001",
            "title": "Install 40 km/h Speed-Limit Sign — Madurantakam School Approach",
            "loc": ("NH-32 Madurantakam Village Approach", "National Highway", "4-Lane Divided", "NH-32", "Chengalpattu", "Tamil Nadu", 12.5094, 79.8851),
            "hazard": "Missing speed-limit signage approaching rural school crossing",
            "severity": "critical",
            "type": "speed_limit_sign",
            "outcome": "Visible 40 km/h speed-limit sign installed 150m ahead of school zone",
            "improvement": "Reduce approach speeds from >65 km/h to <=40 km/h",
            "auth": auth_nhai.id,
            "status": "implemented",
            "verif": "verified_visually",
            "target_days": -25,
            "actual_days": -20,
            "insp_days": -10,
            "due_days": 80,
            "exposure": "high",
            "before_kind": ("speed_limit_sign", "before"),
            "after_kind": ("speed_limit_sign", "after"),
            "run_cv": True,
            "inspections": [(-20, "good", False, "Post-installation verification: 40 km/h IRC-67 sign erected cleanly.")],
            "effectiveness": (
                ("demo", "Pre-intervention radar survey (14 days)", 67.4, 78.2, 40.0, 74.5, 1420, 4, 11),
                ("demo", "Post-intervention radar survey (14 days)", 44.8, 52.1, 40.0, 26.2, 1380, 1, 3),
            ),
        },
        {
            "code": "INT-002",
            "title": "Transverse Rumble Strips — Thiruporur Rural Junction",
            "loc": ("OMR Thiruporur Bypass Junction", "State Highway", "2-Lane Undivided", "SH-49A", "Chengalpattu", "Tamil Nadu", 12.7248, 80.1869),
            "hazard": "High-speed approach into blind rural T-junction without tactile deceleration",
            "severity": "high",
            "type": "rumble_strips",
            "outcome": "6-band thermoplastic yellow rumble strip array installed across both approaches",
            "improvement": "Auditory and tactile speed reduction prior to junction conflict zone",
            "auth": auth_sh.id,
            "status": "implemented",
            "verif": "verified_visually",
            "target_days": -40,
            "actual_days": -35,
            "insp_days": -15,
            "due_days": 45,
            "exposure": "high",
            "before_kind": ("rumble_strips", "before"),
            "after_kind": ("rumble_strips", "after"),
            "run_cv": True,
            "inspections": [(-15, "good", False, "All 6 thermoplastic yellow bars intact with reflective glass beads.")],
            "effectiveness": (
                ("demo", "Baseline pneumatic tube count", 62.1, 73.5, 50.0, 58.0, 980, 3, 9),
                ("demo", "30-day follow-up pneumatic tube count", 47.2, 54.0, 50.0, 21.4, 1020, 1, 2),
            ),
        },
        {
            "code": "INT-003",
            "title": "Sharp Curve Chevron Signs — Pallikonda Ghat Bend",
            "loc": ("NH-48 Pallikonda Curve KM-142", "National Highway", "2-Lane Rural Curve", "NH-48", "Vellore", "Tamil Nadu", 12.9052, 78.9513),
            "hazard": "Unmarked sharp horizontal curve causing night-time run-off-road crashes",
            "severity": "critical",
            "type": "chevron_sign",
            "outcome": "Sequential retroreflective chevron alignment boards along outer curve",
            "improvement": "Improve night curve delineation and reduce run-off-road incidents",
            "auth": auth_nhai.id,
            "status": "maintenance_required",
            "verif": "damaged",
            "target_days": -90,
            "actual_days": -85,
            "insp_days": -5,
            "due_days": -2,  # Overdue inspection/maintenance
            "exposure": "high",
            "before_kind": ("chevron_sign", "before"),
            "after_kind": ("speed_limit_sign", "damaged"),
            "run_cv": True,
            "inspections": [
                (-80, "good", False, "3 chevron boards installed and verified post-work."),
                (-5, "damaged", True, "Center chevron board knocked down by heavy vehicle grazing; urgent replacement required."),
            ],
            "alert": ("damaged_infrastructure", "critical", "assigned", "Damaged chevron alignment assembly at Pallikonda KM-142", "Replace knocked-down central chevron post and inspect foundation anchor."),
        },
        {
            "code": "INT-004",
            "title": "Pedestrian Zebra Crossing — Tambaram Market Spine",
            "loc": ("GST Road Tambaram Sanatorium Crossing", "Urban Arterial", "4-Lane Divided", "NH-32", "Chennai", "Tamil Nadu", 12.9372, 80.1328),
            "hazard": "Faded pedestrian crossing markings in high-footfall commuter corridor",
            "severity": "high",
            "type": "pedestrian_crossing",
            "outcome": "High-contrast thermoplastic zebra crossing and stop line restored",
            "improvement": "Increase pedestrian yielding compliance and crossing visibility",
            "auth": auth_nhai.id,
            "status": "implemented",
            "verif": "verified_visually",
            "target_days": -30,
            "actual_days": -27,
            "insp_days": -8,
            "due_days": 52,
            "exposure": "high",
            "before_kind": ("pedestrian_crossing", "before"),
            "after_kind": ("pedestrian_crossing", "after"),
            "run_cv": True,
            "inspections": [(-8, "good", False, "Zebra bars crisp and unobstructed; pedestrian refuge clear.")],
            "effectiveness": (
                ("demo", "Manual conflict & speed spot check (before)", 53.0, 63.4, 40.0, 61.2, 640, 2, 14),
                ("demo", "Manual conflict & speed spot check (after)", 39.6, 46.8, 40.0, 29.0, 680, 0, 5),
            ),
        },
        {
            "code": "INT-005",
            "title": "W-Beam Crash Barrier — Melmaruvathur Embankment",
            "loc": ("NH-32 Melmaruvathur Bridge Approach", "National Highway", "4-Lane Embankment", "NH-32", "Chengalpattu", "Tamil Nadu", 12.4316, 79.8255),
            "hazard": "Exposed 4m roadside drop-off without protective crash barrier",
            "severity": "critical",
            "type": "crash_barrier",
            "outcome": "120m galvanized W-beam guardrail with reflectorized end-terminals",
            "improvement": "Prevent severe embankment rollovers",
            "auth": auth_nhai.id,
            "status": "under_inspection",
            "verif": "requires_human_inspection",
            "target_days": -22,
            "actual_days": -18,
            "insp_days": -12,
            "due_days": 15,
            "exposure": "high",
            "before_kind": ("crash_barrier", "before"),
            "after_kind": ("crash_barrier", "after"),
            "run_cv": True,
            "inspections": [(-12, "fair", False, "Guardrail installed; post-bolt torque and terminal flaring pending structural sign-off.")],
        },
        {
            "code": "INT-006",
            "title": "Thermoplastic Edge & Centerline Markings — Tindivanam Rural Link",
            "loc": ("Tindivanam - Gingee Rural Corridor KM-18", "Rural Road", "2-Lane Undivided", "ODR-18", "Villupuram", "Tamil Nadu", 12.2389, 79.6498),
            "hazard": "Zero edge delineation causing night head-on and shoulder drop crashes",
            "severity": "high",
            "type": "road_markings",
            "outcome": "Continuous white edge lines and double-yellow no-overtaking centerline",
            "improvement": "Lane discipline and night-time wet visibility",
            "auth": auth_rural.id,
            "status": "implemented",
            "verif": "verified_visually",
            "target_days": -50,
            "actual_days": -45,
            "insp_days": -19,
            "due_days": 40,
            "exposure": "moderate",
            "before_kind": ("road_markings", "before"),
            "after_kind": ("road_markings", "after"),
            "run_cv": True,
            "inspections": [(-19, "good", False, "Lane markings continuous along 1.8 km curve segment.")],
        },
        {
            "code": "INT-007",
            "title": "LED Street Lighting — Sriperumbudur Industrial Crossing",
            "loc": ("NH-48 Sriperumbudur SIPCOT Junction", "National Highway", "Junction", "NH-48", "Kanchipuram", "Tamil Nadu", 12.9675, 79.9419),
            "hazard": "Dark unlit shift-change pedestrian crossing with frequent night near-misses",
            "severity": "critical",
            "type": "streetlight",
            "outcome": "12m twin-arm high-mast LED luminaires illuminating junction approaches",
            "improvement": "Night-time pedestrian and turning vehicle visibility",
            "auth": auth_nhai.id,
            "status": "under_inspection",
            "verif": "partially_verified",
            "target_days": -15,
            "actual_days": -11,
            "insp_days": -7,
            "due_days": 20,
            "exposure": "high",
            "before_kind": ("streetlight", "before"),
            "after_kind": ("streetlight", "after"),
            "run_cv": True,
            "inspections": [(-7, "fair", False, "Poles energized; lux meter verification at outer crosswalk pending.")],
        },
        {
            "code": "INT-008",
            "title": "School Ahead Warning Sign — Uthiramerur Village Road",
            "loc": ("Uthiramerur - Walajabad Rural Link KM-6", "Rural Road", "Village Approach", "MDR-42", "Kanchipuram", "Tamil Nadu", 12.6156, 79.7544),
            "hazard": "Overgrown foliage obstructing warning sign ahead of primary school",
            "severity": "medium",
            "type": "warning_sign",
            "outcome": "Clear sightline and relocate triangular warning sign 30m upstream",
            "improvement": "Restore advance warning visibility to >=120m",
            "auth": auth_rural.id,
            "status": "maintenance_required",
            "verif": "damaged",
            "target_days": -65,
            "actual_days": -60,
            "insp_days": -4,
            "due_days": -5,
            "exposure": "moderate",
            "before_kind": ("warning_sign", "before"),
            "after_kind": ("warning_sign", "damaged"),
            "run_cv": True,
            "inspections": [
                (-55, "good", False, "Sign relocated and vegetation trimmed."),
                (-4, "obstructed", True, "Monsoon foliage growth again obscuring triangular warning sign face."),
            ],
            "alert": ("obstructed_sign", "high", "open", "Foliage obstructing warning sign at Uthiramerur KM-6", "Schedule roadside vegetation clearing within 72 hours."),
        },
        {
            "code": "INT-009",
            "title": "Speed-Limit 50 Sign — Chengalpattu Bypass Merge",
            "loc": ("NH-32 Chengalpattu Bypass North Merge", "National Highway", "4-Lane Divided", "NH-32", "Chengalpattu", "Tamil Nadu", 12.6921, 79.9762),
            "hazard": "Missing speed transition signage at rural-to-urban bypass merge",
            "severity": "high",
            "type": "speed_limit_sign",
            "outcome": "Install twin 50 km/h regulatory signs on median and shoulder",
            "improvement": "Smooth speed transition into urban merge",
            "auth": auth_nhai.id,
            "status": "planned",
            "verif": "pending_verification",
            "target_days": 14,
            "actual_days": None,
            "insp_days": -3,
            "due_days": 14,
            "exposure": "high",
            "before_kind": ("speed_limit_sign", "before"),
            "after_kind": None,
            "run_cv": False,
            "inspections": [],
            "alert": ("pending_verification", "medium", "open", "Awaiting installation & verification at Chengalpattu Merge", "Complete sign installation before target date and upload after-photo."),
        },
        {
            "code": "INT-010",
            "title": "Crash Barrier Repair — Mahabalipuram ECR Bend",
            "loc": ("ECR Mahabalipuram Coastal Curve KM-51", "State Highway", "2-Lane Undivided", "SH-49", "Chengalpattu", "Tamil Nadu", 12.6269, 80.1927),
            "hazard": "Corroded and impact-bent guardrail leaving coastal drop-off exposed",
            "severity": "high",
            "type": "crash_barrier",
            "outcome": "Replace 45m damaged W-beam panels and corroded posts",
            "improvement": "Restore containment integrity along coastal curve",
            "auth": auth_sh.id,
            "status": "maintenance_required",
            "verif": "damaged",
            "target_days": -45,
            "actual_days": -40,
            "insp_days": -6,
            "due_days": -3,
            "exposure": "moderate",
            "before_kind": ("crash_barrier", "before"),
            "after_kind": ("crash_barrier", "damaged"),
            "run_cv": True,
            "inspections": [(-6, "damaged", True, "Post-storm collision bent 18m of newly installed W-beam rail.")],
            "alert": ("damaged_infrastructure", "critical", "open", "Impact-damaged crash barrier on ECR KM-51", "Deploy barrier maintenance crew and install temporary delineators."),
        },
        {
            "code": "INT-011",
            "title": "Rumble Strips — Mamandur Rural Bus Stop",
            "loc": ("NH-32 Mamandur Bus Bay Approach", "National Highway", "4-Lane Divided", "NH-32", "Chengalpattu", "Tamil Nadu", 12.6012, 79.9295),
            "hazard": "High-speed buses & trucks passing rural bus boarding zone",
            "severity": "high",
            "type": "rumble_strips",
            "outcome": "Install 5-bar speed calming rumble strip set ahead of bus bay",
            "improvement": "Warn approaching drivers of pedestrian boarding activity",
            "auth": auth_nhai.id,
            "status": "maintenance_required",
            "verif": "partially_verified",
            "target_days": -110,
            "actual_days": -105,
            "insp_days": -9,
            "due_days": -1,
            "exposure": "high",
            "before_kind": ("rumble_strips", "before"),
            "after_kind": ("rumble_strips", "damaged"),
            "run_cv": True,
            "inspections": [(-9, "deteriorated", True, "Thermoplastic strips severely abraded by heavy freight axles.")],
            "alert": ("deteriorated_markings", "high", "acknowledged", "Abraded rumble strips at Mamandur Bus Bay", "Re-lay high-durability raised profile rumble bars."),
        },
        {
            "code": "INT-012",
            "title": "Pedestrian Crossing — Guduvanchery Railway Approach",
            "loc": ("Guduvanchery Station Feeder Road", "Rural Road", "Village Approach", "ODR-09", "Chengalpattu", "Tamil Nadu", 12.8453, 80.0604),
            "hazard": "Unmarked commuter crossing between railway gate and bus stand",
            "severity": "medium",
            "type": "pedestrian_crossing",
            "outcome": "Paint zebra crossing and install pedestrian ahead warning sign",
            "improvement": "Channelize commuter crossing at single high-visibility point",
            "auth": auth_rural.id,
            "status": "in_progress",
            "verif": "pending_verification",
            "target_days": 7,
            "actual_days": None,
            "insp_days": -14,
            "due_days": 7,
            "exposure": "moderate",
            "before_kind": ("pedestrian_crossing", "before"),
            "after_kind": None,
            "run_cv": False,
            "inspections": [],
            "effectiveness": (
                ("unavailable", "Baseline speed survey not yet collected by local authority", None, None, 30.0, None, None, None, None),
                None,
            ),
        },
    ]

    for sp in specs:
        lname, rcat, rtype, hcode, dist, state, lat, lon = sp["loc"]
        loc = RoadLocation(
            name=lname,
            road_category=rcat,
            road_type=rtype,
            highway_code=hcode,
            district=dist,
            state=state,
            latitude=lat,
            longitude=lon,
            geom_wkt=f"POINT({lon} {lat})",
            is_demo=True,
        )
        db.add(loc)
        db.flush()

        item = Intervention(
            code=sp["code"],
            location_id=loc.id,
            title=sp["title"],
            identified_hazard=sp["hazard"],
            severity=sp["severity"],
            intervention_type=sp["type"],
            expected_outcome=sp["outcome"],
            expected_safety_improvement=sp["improvement"],
            responsible_authority_id=sp["auth"],
            status=sp["status"],
            verification_status=sp["verif"],
            target_completion_date=today + timedelta(days=sp["target_days"]),
            actual_completion_date=(today + timedelta(days=sp["actual_days"])) if sp["actual_days"] is not None else None,
            inspection_date=(today + timedelta(days=sp["insp_days"])) if sp["insp_days"] is not None else None,
            next_inspection_due=(today + timedelta(days=sp["due_days"])) if sp["due_days"] is not None else None,
            description=f"[DEMO DATA] {sp['hazard']}. Proposed corrective action: {sp['outcome']}.",
            traffic_exposure=sp["exposure"],
            is_demo=True,
            created_by_id=u_auth.id,
        )
        db.add(item)
        db.flush()

        # Before image
        b_ev = None
        if sp["before_kind"]:
            b_img = _render_scene_pair(*sp["before_kind"])
            b_fname = f"{sp['code']}_before.jpg"
            b_path, b_url, b_size, b_sha, b_w, b_h = _save_demo_image(b_fname, b_img, upload_dir, demo_img_dir)
            item.before_image_url = b_url
            b_ev = EvidenceFile(
                intervention_id=item.id,
                file_type="before",
                original_filename=b_fname,
                stored_filename=b_fname,
                storage_path=b_path,
                public_url=b_url,
                content_type="image/jpeg",
                file_size_bytes=b_size,
                sha256_hash=b_sha,
                width=b_w,
                height=b_h,
                evidence_source="synthetic_demo",
                image_quality_status="adequate",
                weather_condition="clear",
                lighting_condition="night" if item.intervention_type == "streetlight" else "daylight",
                reported_latitude=lat,
                reported_longitude=lon,
                uploaded_by_id=u_insp.id,
                is_demo=True,
            )
            db.add(b_ev)
            db.flush()

        # After image
        a_ev = None
        if sp["after_kind"]:
            a_img = _render_scene_pair(*sp["after_kind"])
            a_fname = f"{sp['code']}_after.jpg"
            a_path, a_url, a_size, a_sha, a_w, a_h = _save_demo_image(a_fname, a_img, upload_dir, demo_img_dir)
            item.after_image_url = a_url
            a_ev = EvidenceFile(
                intervention_id=item.id,
                file_type="after",
                original_filename=a_fname,
                stored_filename=a_fname,
                storage_path=a_path,
                public_url=a_url,
                content_type="image/jpeg",
                file_size_bytes=a_size,
                sha256_hash=a_sha,
                width=a_w,
                height=a_h,
                evidence_source="synthetic_demo",
                image_quality_status="adequate",
                weather_condition="clear",
                lighting_condition="night" if item.intervention_type == "streetlight" else "daylight",
                reported_latitude=lat,
                reported_longitude=lon,
                uploaded_by_id=u_insp.id,
                is_demo=True,
            )
            db.add(a_ev)
            db.flush()

            if sp["run_cv"]:
                cv_res = run_verification_pipeline(
                    after_path=a_ev.storage_path,
                    expected_infrastructure=item.intervention_type,
                    before_path=b_ev.storage_path if b_ev else None,
                    use_gemini=False,
                )
                verif_rec = AIVerification(
                    intervention_id=item.id,
                    before_evidence_id=b_ev.id if b_ev else None,
                    after_evidence_id=a_ev.id,
                    model_name=cv_res["model_name"],
                    model_version=cv_res["model_version"],
                    gemini_used=False,
                    expected_infrastructure=item.intervention_type,
                    detected_objects=cv_res["detected_objects"],
                    verification_status=sp["verif"],
                    overall_condition=cv_res["overall_condition"],
                    confidence_score=cv_res["confidence_score"],
                    uncertainty_flags=cv_res["uncertainty_flags"],
                    explanation=cv_res["explanation"],
                    recommended_action=cv_res["recommended_action"],
                    comparison_summary=cv_res["comparison_summary"],
                    requires_human_review=False if sp["verif"] == "verified_visually" else cv_res["requires_human_review"],
                    human_reviewed_by_id=u_auth.id if sp["verif"] == "verified_visually" else None,
                    human_override_status=sp["verif"] if sp["verif"] == "verified_visually" else None,
                    human_review_notes="Authority confirmed visual evidence in demo scenario." if sp["verif"] == "verified_visually" else None,
                    reviewed_at=datetime.now(timezone.utc) if sp["verif"] == "verified_visually" else None,
                    is_demo=True,
                )
                db.add(verif_rec)

        # Inspections
        for idx_ins, (d_off, cond, req_m, note) in enumerate(sp.get("inspections", [])):
            ins = Inspection(
                intervention_id=item.id,
                inspector_id=u_insp.id,
                inspection_date=today + timedelta(days=d_off),
                latitude=lat,
                longitude=lon,
                condition=cond,
                notes=f"[DEMO DATA] {note}",
                findings=note,
                requires_maintenance=req_m,
                evidence_file_id=a_ev.id if a_ev else None,
                weather_condition="clear",
                lighting_condition="night" if item.intervention_type == "streetlight" else "daylight",
                road_condition="good_dry" if cond in ("good", "fair") else "deteriorated_wear",
                image_quality="clear_usable" if a_ev else "no_photo",
                evidence_provenance="demo_synthetic",
                traffic_volume_vpd=14500 if sp["exposure"] == "high" else (6200 if sp["exposure"] == "moderate" else 1850),
                pedestrian_activity="high" if item.intervention_type == "pedestrian_crossing" else "moderate",
                gps_accuracy_m=8.0,
                is_demo=True,
            )
            db.add(ins)
            db.flush()

        # Alert
        if "alert" in sp:
            atype, asev, astat, atitle, arec = sp["alert"]
            al = MaintenanceAlert(
                intervention_id=item.id,
                alert_type=atype,
                severity=asev,
                status=astat,
                title=atitle,
                description=f"[DEMO DATA] {item.title} requires action under {atype.replace('_', ' ')}.",
                recommendation=arec,
                assigned_to_id=u_maint.id if astat == "assigned" else None,
                is_demo=True,
            )
            db.add(al)

        # Effectiveness
        if "effectiveness" in sp:
            bef, aft = sp["effectiveness"]
            for period_name, tup in [("before", bef), ("after", aft)]:
                if tup is None:
                    continue
                src_type, win, avg_s, p85_s, lim_s, viol_p, samp, acc, nm = tup
                med_s = round(avg_s - 1.4, 1) if avg_s is not None else None
                speed_dist = (
                    {
                        "under_limit_pct": round(max(5.0, 100.0 - float(viol_p or 0)), 1),
                        "limit_to_plus10_pct": round(min(float(viol_p or 0), (float(viol_p or 0)) * 0.62), 1),
                        "plus10_to_plus20_pct": round((float(viol_p or 0)) * 0.28, 1),
                        "over_plus20_pct": round((float(viol_p or 0)) * 0.10, 1),
                    }
                    if avg_s is not None and viol_p is not None
                    else None
                )
                db.add(
                    EffectivenessMeasurement(
                        intervention_id=item.id,
                        period=period_name,
                        data_source_type=src_type,
                        measurement_window=win,
                        avg_speed_kmh=avg_s,
                        median_speed_kmh=med_s,
                        p85_speed_kmh=p85_s,
                        speed_limit_kmh=lim_s,
                        violation_rate_pct=viol_p,
                        vehicle_count=samp,
                        sample_size=samp,
                        speed_distribution=speed_dist,
                        time_of_day_window="07:00-11:00 & 16:00-20:00" if avg_s is not None else None,
                        traffic_volume_vph=420 if sp["exposure"] == "high" else 185,
                        heavy_vehicle_pct=24.0 if sp["exposure"] == "high" else 12.0,
                        weather_condition="clear_dry" if avg_s is not None else "unavailable",
                        road_geometry_notes=f"{rtype} segment ({hcode or 'Rural Corridor'})",
                        enforcement_present="no" if src_type == "demo" else "unavailable",
                        season_label="post_monsoon_dry",
                        study_design="demo_synthetic" if src_type == "demo" else "simple_before_after",
                        accident_count=acc,
                        near_miss_count=nm,
                        notes="Synthetic demo speed & conflict observation dataset." if src_type == "demo" else "Field measurement pending.",
                        is_demo=True,
                    )
                )

    db.add(
        ActivityLog(
            user_id=u_admin.id,
            action="demo_dataset_initialized",
            entity_type="system",
            entity_id="seed_v1",
            details={"interventions_seeded": len(specs), "note": "All records clearly marked as DEMO DATA"},
        )
    )
    db.commit()
