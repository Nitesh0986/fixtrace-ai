from datetime import date
from io import BytesIO
import cv2
import numpy as np


def _make_jpeg_bytes(with_speed_sign: bool = True) -> bytes:
    img = np.full((480, 640, 3), (75, 78, 82), dtype=np.uint8)
    img[:200, :] = (190, 175, 150)
    if with_speed_sign:
        cv2.rectangle(img, (450, 160), (460, 340), (150, 150, 150), -1)
        cv2.circle(img, (455, 150), 48, (245, 245, 245), -1)
        cv2.circle(img, (455, 150), 48, (30, 30, 220), 10)
        cv2.putText(img, "40", (425, 165), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (15, 15, 15), 4)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def _login(client, email: str, password: str = "Fixtrace@2027") -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_health_and_seeded_dashboard(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

    dash = client.get("/api/analytics/dashboard")
    assert dash.status_code == 200
    data = dash.json()
    assert data["kpis"]["total_interventions"] >= 12
    assert data["contains_demo_data"] is True


def test_auth_register_login_and_rbac(client):
    # Unauthenticated mutation rejected
    unauth = client.post(
        "/api/interventions",
        json={
            "location": {
                "name": "Test Road",
                "road_category": "Rural Road",
                "road_type": "2-Lane Undivided",
                "latitude": 12.8,
                "longitude": 80.1,
            },
            "title": "Unauthorized attempt",
            "identified_hazard": "Missing sign",
            "severity": "high",
            "intervention_type": "speed_limit_sign",
            "expected_outcome": "Install sign",
        },
    )
    assert unauth.status_code == 401

    # Register new evaluator
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "new_eval@example.com",
            "full_name": "New Evaluator",
            "password": "Password123!",
            "role": "evaluator",
        },
    )
    assert reg.status_code == 201
    eval_token = reg.json()["access_token"]

    # Read-only evaluator forbidden from creating interventions
    forbidden = client.post(
        "/api/interventions",
        headers={"Authorization": f"Bearer {eval_token}"},
        json={
            "location": {
                "name": "Test Road",
                "road_category": "Rural Road",
                "road_type": "2-Lane Undivided",
                "latitude": 12.8,
                "longitude": 80.1,
            },
            "title": "Forbidden attempt",
            "identified_hazard": "Missing sign",
            "severity": "high",
            "intervention_type": "speed_limit_sign",
            "expected_outcome": "Install sign",
        },
    )
    assert forbidden.status_code == 403

    # Inspector cannot access admin-only users list
    insp_token = _login(client, "inspector@fixtrace.gov.in")
    users_forb = client.get("/api/users", headers={"Authorization": f"Bearer {insp_token}"})
    assert users_forb.status_code == 403

    # Admin can access /api/users
    admin_token = _login(client, "admin@fixtrace.gov.in")
    users_ok = client.get("/api/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert users_ok.status_code == 200
    assert len(users_ok.json()) >= 5


def test_full_intervention_lifecycle_upload_ai_inspection_alert_pdf(client):
    auth_token = _login(client, "authority@fixtrace.gov.in")
    headers = {"Authorization": f"Bearer {auth_token}"}

    # 1. Create intervention
    create_res = client.post(
        "/api/interventions",
        headers=headers,
        json={
            "location": {
                "name": "Kelambakkam - Kovalam Link KM-4",
                "road_category": "Rural Road",
                "road_type": "2-Lane Undivided",
                "district": "Chengalpattu",
                "state": "Tamil Nadu",
                "latitude": 12.7891,
                "longitude": 80.2214,
            },
            "title": "Install 40 km/h Speed-Limit Sign — Kelambakkam School",
            "identified_hazard": "Missing speed limit sign at village school approach",
            "severity": "critical",
            "intervention_type": "speed_limit_sign",
            "expected_outcome": "Install visible 40 km/h sign 120m before school gate",
            "status": "planned",
            "target_completion_date": str(date.today()),
        },
    )
    assert create_res.status_code == 201, create_res.text
    int_id = create_res.json()["id"]

    # 2. Reject unsupported file upload (.txt)
    bad_upload = client.post(
        "/api/evidence/upload",
        headers=headers,
        data={"intervention_id": str(int_id), "file_type": "after"},
        files={"file": ("bad.txt", b"not an image", "text/plain")},
    )
    assert bad_upload.status_code == 400

    # 3. Upload BEFORE image (no sign) and AFTER image (with sign)
    before_bytes = _make_jpeg_bytes(with_speed_sign=False)
    up_before = client.post(
        "/api/evidence/upload",
        headers=headers,
        data={"intervention_id": str(int_id), "file_type": "before"},
        files={"file": ("before_road.jpg", BytesIO(before_bytes), "image/jpeg")},
    )
    assert up_before.status_code == 201, up_before.text
    before_id = up_before.json()["id"]

    after_bytes = _make_jpeg_bytes(with_speed_sign=True)
    up_after = client.post(
        "/api/evidence/upload",
        headers=headers,
        data={"intervention_id": str(int_id), "file_type": "after"},
        files={"file": ("after_road.jpg", BytesIO(after_bytes), "image/jpeg")},
    )
    assert up_after.status_code == 201, up_after.text
    after_id = up_after.json()["id"]

    # 4. Run AI Verification Pipeline (with Gemini fallback disabled/absent -> local CV)
    verif_res = client.post(
        "/api/verification/analyze",
        headers=headers,
        json={
            "intervention_id": int_id,
            "before_evidence_id": before_id,
            "after_evidence_id": after_id,
            "use_gemini": True,
        },
    )
    assert verif_res.status_code == 201, verif_res.text
    vdata = verif_res.json()
    assert vdata["verification_status"] in ("verified_visually", "partially_verified")
    assert vdata["confidence_score"] > 0.5
    assert vdata["comparison_summary"] is not None

    # 5. Test missing infrastructure scenario (re-analyze before_id as after_id)
    missing_res = client.post(
        "/api/verification/analyze",
        headers=headers,
        json={
            "intervention_id": int_id,
            "after_evidence_id": before_id,
            "use_gemini": False,
        },
    )
    assert missing_res.status_code == 201
    assert missing_res.json()["verification_status"] in ("not_detected", "requires_human_inspection")
    assert missing_res.json()["requires_human_review"] is True

    # 6. Human review override
    review_res = client.post(
        f"/api/verification/{vdata['id']}/review",
        headers=headers,
        json={
            "override_status": "verified_visually",
            "review_notes": "Confirmed 40 km/h sign alignment in field audit.",
        },
    )
    assert review_res.status_code == 200
    assert review_res.json()["human_override_status"] == "verified_visually"

    # 7. Create subsequent deteriorated inspection -> auto-creates maintenance alert
    insp_res = client.post(
        "/api/inspections",
        headers=headers,
        json={
            "intervention_id": int_id,
            "inspection_date": str(date.today()),
            "condition": "damaged",
            "notes": "Post bent after heavy monsoon wind.",
            "requires_maintenance": True,
        },
    )
    assert insp_res.status_code == 201

    alerts_res = client.get(f"/api/alerts?intervention_id={int_id}")
    assert alerts_res.status_code == 200
    alerts_list = alerts_res.json()
    assert len(alerts_list) >= 1
    alert_id = alerts_list[0]["id"]

    # Update alert status
    patch_alert = client.patch(
        f"/api/alerts/{alert_id}",
        headers=headers,
        json={"status": "acknowledged"},
    )
    assert patch_alert.status_code == 200
    assert patch_alert.json()["status"] == "acknowledged"

    # 8. Report JSON & PDF generation
    rep_json = client.get(f"/api/reports/intervention/{int_id}")
    assert rep_json.status_code == 200
    assert rep_json.json()["executive_summary"]["title"].startswith("Install 40 km/h")

    rep_pdf = client.get(f"/api/reports/export/{int_id}")
    assert rep_pdf.status_code == 200
    assert rep_pdf.headers["content-type"] == "application/pdf"
    assert rep_pdf.content.startswith(b"%PDF")

    # 9. Delete intervention cleanup
    del_res = client.delete(f"/api/interventions/{int_id}", headers=headers)
    assert del_res.status_code == 200


def test_assistant_and_analytics_endpoints(client):
    eff = client.get("/api/analytics/effectiveness")
    assert eff.status_code == 200
    assert "comparisons" in eff.json()

    risk = client.get("/api/analytics/risk-prioritization")
    assert risk.status_code == 200
    assert len(risk.json()) >= 12

    clusters = client.get("/api/analytics/clusters")
    assert clusters.status_code == 200

    assist = client.post("/api/analytics/assistant", json={"question": "Which interventions need immediate attention?"})
    assert assist.status_code == 200
    assert len(assist.json()["records"]) > 0


def test_security_hardening_and_audit_trail(client):
    import pytest
    from app.core.config import Settings

    # 1. Production secret enforcement
    with pytest.raises(ValueError):
        Settings(ENVIRONMENT="production")

    # 2. Invalid sort_by does not cause SQLAlchemy 500
    sort_res = client.get("/api/interventions?sort_by=location&sort_order=desc")
    assert sort_res.status_code == 200

    # 3. Path traversal rejection on /api/uploads/
    trav = client.get("/api/uploads/..fixtrace.db")
    assert trav.status_code in (400, 404)

    # 4. Maintenance role cannot alter GPS location coordinates
    maint_token = _login(client, "maintenance@fixtrace.gov.in")
    forb = client.put(
        "/api/interventions/1",
        headers={"Authorization": f"Bearer {maint_token}"},
        json={
            "location": {
                "name": "Tampered GPS",
                "road_category": "Rural Road",
                "road_type": "2-Lane Undivided",
                "latitude": 10.0,
                "longitude": 77.0,
            }
        },
    )
    assert forb.status_code == 403

    # 5. Activity log captures audit events
    logs_res = client.get("/api/activity-logs?limit=20", headers={"Authorization": f"Bearer {maint_token}"})
    assert logs_res.status_code == 200
    assert len(logs_res.json()) > 0
