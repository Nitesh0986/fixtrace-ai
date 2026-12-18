from io import BytesIO
from pathlib import Path
from PIL import Image

from app.utils.file_validation import _assess_image_quality


def _auth_header(client, email: str, password: str = "Fixtrace@2027") -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _make_sharp_image_bytes(with_fake_exif_gps: bool = False) -> bytes:
    img = Image.new("RGB", (640, 420), (135, 145, 155))
    # Paint crisp high-contrast stripes so Laplacian sharpness is well above blurry threshold
    for x in range(60, 580, 40):
        for y in range(60, 360):
            color = (240, 240, 240) if (x // 40) % 2 == 0 else (30, 35, 40)
            img.putpixel((x, y), color)
            img.putpixel((x + 10, y), color)

    buf = BytesIO()
    if with_fake_exif_gps:
        from fractions import Fraction
        exif = Image.Exif()
        exif[36867] = "2026:12:15 10:15:30"
        exif[0x8825] = {
            1: "N",
            2: (Fraction(12, 1), Fraction(49, 1), Fraction(12, 1)),
            3: "E",
            4: (Fraction(80, 1), Fraction(2, 1), Fraction(45, 1)),
        }
        img.save(buf, format="JPEG", exif=exif, quality=92)
    else:
        img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def test_pilot_field_inspection_exif_verification_speed_and_reports(client):
    insp_hdr = _auth_header(client, "inspector@fixtrace.gov.in")
    auth_hdr = _auth_header(client, "authority@fixtrace.gov.in")
    eval_hdr = _auth_header(client, "evaluator@fixtrace.gov.in")

    # 1. Pick existing seeded intervention
    items = client.get("/api/interventions").json()
    assert len(items) >= 1
    int_id = items[0]["id"]

    # 2. Upload image containing client EXIF GPS and verify it is recorded as untrusted metadata + stripped from file
    jpg_bytes = _make_sharp_image_bytes(with_fake_exif_gps=True)
    up = client.post(
        "/api/evidence/upload",
        headers=insp_hdr,
        data={
            "intervention_id": str(int_id),
            "file_type": "inspection",
            "evidence_source": "mobile_app",
            "reported_latitude": "12.8200",
            "reported_longitude": "80.0400",
            "weather_condition": "clear",
            "lighting_condition": "daylight",
        },
        files={"file": ("field_gps_photo.jpg", jpg_bytes, "image/jpeg")},
    )
    assert up.status_code == 201, up.text
    ev = up.json()
    assert ev["evidence_source"] == "mobile_app"
    assert ev["exif_gps_present"] is True
    assert ev["exif_gps_latitude"] is not None
    assert "not verified as tamper-proof" in ev["gps_trust_note"].lower()
    assert ev["sha256_hash"] and len(ev["sha256_hash"]) == 64

    # Saved image on disk must have EXIF stripped
    saved_path = Path("uploads") / ev["stored_filename"]
    if saved_path.exists():
        stored_img = Image.open(saved_path)
        assert len(stored_img.getexif()) == 0

    # 3. Run AI verification & confirm 4-layer distinction is exposed alongside SHA-256 provenance
    ver = client.post(
        "/api/verification/analyze",
        headers=insp_hdr,
        json={"intervention_id": int_id, "after_evidence_id": ev["id"], "use_gemini": False},
    )
    assert ver.status_code == 201, ver.text
    vdata = ver.json()
    assert vdata["evidence_sha256"] == ev["sha256_hash"]
    layers = vdata["verification_layers"]
    assert "not_established_by_imagery" in layers["functional_verification"]
    assert "requires_controlled_speed_or_crash_study" in layers["safety_effectiveness"]

    # Human reviewer records decision
    rev = client.post(
        f"/api/verification/{vdata['id']}/review",
        headers=auth_hdr,
        json={"override_status": "verified_visually", "review_notes": "Confirmed visually in pilot audit."},
    )
    assert rev.status_code == 200
    assert rev.json()["human_override_status"] == "verified_visually"

    # 4. Field inspection creation with weather/lighting/road metadata + unavailable fallback
    ins = client.post(
        "/api/inspections",
        headers=insp_hdr,
        json={
            "intervention_id": int_id,
            "inspection_date": "2026-12-15",
            "condition": "deteriorated",
            "notes": "Pilot visibility degraded due to monsoon splatter",
            "weather_condition": "rain",
            "lighting_condition": "dusk",
            "road_condition": "wet_slippery",
            "image_quality": "clear_usable",
            "evidence_provenance": "field_inspector_capture",
            "pedestrian_activity": "high",
            "evidence_file_id": ev["id"],
        },
    )
    assert ins.status_code == 201, ins.text
    ins_data = ins.json()
    assert ins_data["weather_condition"] == "rain"
    assert ins_data["pedestrian_activity"] == "high"
    assert ins_data["traffic_volume_vpd"] is None

    # 5. Speed observation entry with median, vehicle count, confounders & control corridor
    for period, mean_v, med_v, p85_v, ctrl_v in [
        ("before", 66.0, 64.5, 78.0, 65.0),
        ("after", 48.0, 47.0, 56.0, 63.5),
    ]:
        eff_res = client.post(
            "/api/analytics/effectiveness",
            headers=insp_hdr,
            json={
                "intervention_id": int_id,
                "period": period,
                "data_source_type": "measured",
                "measurement_window": f"14-day {period} radar survey",
                "avg_speed_kmh": mean_v,
                "median_speed_kmh": med_v,
                "p85_speed_kmh": p85_v,
                "speed_limit_kmh": 50.0,
                "violation_rate_pct": 62.0 if period == "before" else 18.0,
                "vehicle_count": 450,
                "time_of_day_window": "08:00-11:00",
                "traffic_volume_vph": 320,
                "heavy_vehicle_pct": 21.5,
                "weather_condition": "clear_dry",
                "enforcement_present": "no",
                "study_design": "before_after_with_control",
                "control_site_name": "Untreated Parallel SH Segment",
                "control_avg_speed_kmh": ctrl_v,
            },
        )
        assert eff_res.status_code == 201, eff_res.text

    eff_all = client.get(f"/api/analytics/effectiveness?intervention_id={int_id}").json()
    comp = eff_all["comparisons"][0]
    assert comp["deltas"]["median_speed_delta_kmh"] == -17.5
    # DiD = (48 - 66) - (63.5 - 65.0) = -18.0 - (-1.5) = -16.5
    assert comp["deltas"]["control_adjusted_did_avg_kmh"] == -16.5

    # 6. Pilot analytics dashboard & Authority Summary + PDF export
    pilot = client.get("/api/analytics/pilot")
    assert pilot.status_code == 200
    pdata = pilot.json()
    assert pdata["kpis"]["monitored_locations"] >= 1
    assert pdata["kpis"]["measured_speed_observations"] >= 2

    summary = client.get("/api/reports/authority-summary")
    assert summary.status_code == 200
    assert summary.json()["summary"]["total_interventions"] >= 1

    pdf_resp = client.get("/api/reports/export-summary")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content[:4] == b"%PDF"

    # 7. RBAC: Read-only evaluator cannot mutate inspections, speed surveys, or human reviews
    forbid_eff = client.post(
        "/api/analytics/effectiveness",
        headers=eval_hdr,
        json={"intervention_id": int_id, "period": "after", "data_source_type": "measured"},
    )
    assert forbid_eff.status_code == 403

    forbid_rev = client.post(
        f"/api/verification/{vdata['id']}/review",
        headers=eval_hdr,
        json={"override_status": "verified_visually", "review_notes": "Should fail"},
    )
    assert forbid_rev.status_code == 403


def test_quality_assessment_detects_dark_image():
    dark = Image.new("RGB", (200, 200), (15, 15, 15))
    assert _assess_image_quality(dark) == "low_light"
