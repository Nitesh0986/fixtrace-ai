from unittest.mock import patch


def _auth_header(client, email: str, password: str = "Fixtrace@2027") -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_copilot_requires_authentication(client):
    assert client.post("/api/copilot/query", json={"question": "Which alerts are overdue?"}).status_code == 401
    assert client.get("/api/copilot/priorities").status_code == 401
    assert client.get("/api/copilot/report/1").status_code == 401


def test_copilot_all_grounded_queries_and_ambiguous_fallback(client):
    hdr = _auth_header(client, "authority@fixtrace.gov.in")

    questions = [
        ("Which road interventions require immediate human inspection?", "immediate_inspection"),
        ("Which verified interventions have subsequently deteriorated?", "deteriorated_after_verification"),
        ("Which maintenance alerts are overdue?", "overdue_alerts"),
        ("Which road locations have incomplete evidence?", "incomplete_evidence"),
        ("Summarize the inspection history of INT-001.", "road_history"),
        ("Which interventions have insufficient verification evidence?", "insufficient_verification"),
        ("Generate a summary of pending maintenance activities.", "pending_maintenance"),
        ("What information is missing before evaluating intervention effectiveness?", "missing_effectiveness_data"),
    ]
    for q, expected_intent in questions:
        r = client.post("/api/copilot/query", headers=hdr, json={"question": q, "use_gemini": False})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["intent"] == expected_intent
        assert data["llm_provider"] == "deterministic_rule_engine"
        assert len(data["verified_database_facts"]) >= 1
        assert len(data["recommendations_requiring_human_approval"]) >= 1
        assert all(rec["requires_human_approval"] for rec in data["recommendations_requiring_human_approval"])
        assert "never certifies road safety" in data["responsible_ai_notice"].lower()

    # Ambiguous or unknown code query must NOT hallucinate INT-999
    amb = client.post(
        "/api/copilot/query",
        headers=hdr,
        json={"question": "Summarize inspection history for INT-999 Unknown Highway", "use_gemini": False},
    )
    assert amb.status_code == 200
    adata = amb.json()
    assert any("no exact matching corridor" in m.lower() for m in adata["missing_information"])


def test_copilot_summarize_report_pdf_and_missing_id(client):
    hdr = _auth_header(client, "inspector@fixtrace.gov.in")

    # Missing intervention -> 404
    assert client.post("/api/copilot/summarize", headers=hdr, json={"intervention_id": 99999}).status_code == 404
    assert client.get("/api/copilot/report/99999", headers=hdr).status_code == 404

    items = client.get("/api/interventions").json()
    int_id = items[0]["id"]

    summ = client.post("/api/copilot/summarize", headers=hdr, json={"intervention_id": int_id, "use_gemini": False})
    assert summ.status_code == 200
    sdata = summ.json()
    assert sdata["intent"] == "evidence_summarization"
    assert len(sdata["verified_database_facts"]) >= 4

    rep = client.get(f"/api/copilot/report/{int_id}", headers=hdr)
    assert rep.status_code == 200
    rdata = rep.json()
    assert "road_location" in rdata
    assert "intervention_details" in rdata
    assert "missing_information" in rdata
    assert len(rdata["suggested_next_actions"]) >= 1

    pdf = client.get(f"/api/copilot/report/{int_id}/pdf", headers=hdr)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"


def test_copilot_prioritization_and_rbac_enforcement(client):
    eval_hdr = _auth_header(client, "evaluator@fixtrace.gov.in")
    maint_hdr = _auth_header(client, "maintenance@fixtrace.gov.in")
    auth_hdr = _auth_header(client, "authority@fixtrace.gov.in")

    # Maintenance role receives priority list with assignment flag
    pr = client.get("/api/copilot/priorities", headers=maint_hdr)
    assert pr.status_code == 200
    pdata = pr.json()
    assert pdata["role"] == "maintenance"
    assert len(pdata["priorities"]) >= 1
    first = pdata["priorities"][0]
    assert "reasons" in first and "supporting_evidence" in first
    assert "recommended_next_inspection" in first and "suggested_maintenance_action" in first
    assert "not a scientifically validated crash-risk prediction" in first["disclaimer"].lower()

    # Evaluator receives read-only framing and CANNOT execute escalation mutation (403)
    eq = client.post("/api/copilot/query", headers=eval_hdr, json={"question": "Summarize pending maintenance.", "use_gemini": False})
    assert eq.status_code == 200
    assert "read-only" in eq.json()["role_scope"].lower()
    assert "evaluator audit note" in eq.json()["recommendations_requiring_human_approval"][0]["action"].lower()

    int_id = first["intervention_id"]
    assert client.post(f"/api/copilot/actions/escalate?intervention_id={int_id}", headers=eval_hdr).status_code == 403
    assert client.post(f"/api/copilot/actions/escalate?intervention_id={int_id}", headers=maint_hdr).status_code == 403

    # Authority role CAN approve escalation and log audit trail
    esc = client.post(f"/api/copilot/actions/escalate?intervention_id={int_id}", headers=auth_hdr)
    assert esc.status_code == 201
    assert esc.json()["status"] == "open"


def test_copilot_gemini_success_and_failure_fallback(client, monkeypatch):
    hdr = _auth_header(client, "admin@fixtrace.gov.in")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    # 1) Simulate Gemini network timeout -> must gracefully fall back to deterministic engine
    with patch("app.services.copilot_service._post_gemini", side_effect=TimeoutError("simulated timeout")):
        fail_res = client.post(
            "/api/copilot/query",
            headers=hdr,
            json={"question": "Which alerts are overdue?", "use_gemini": True},
        )
        assert fail_res.status_code == 200
        fdata = fail_res.json()
        assert fdata["llm_provider"] == "deterministic_rule_engine"
        assert fdata["gemini_used"] is False
        assert "timeout" in (fdata["gemini_fallback_reason"] or "").lower()

    # 2) Simulate valid Gemini JSON response -> returns gemini attribution while keeping DB facts intact
    fake_gemini_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": '{"ai_interpretation": "Grounded Gemini synthesis: prioritize open critical alerts for crew review."}'}
                    ]
                }
            }
        ]
    }

    with patch("app.services.copilot_service._post_gemini", return_value=fake_gemini_payload):
        ok_res = client.post(
            "/api/copilot/query",
            headers=hdr,
            json={"question": "Which alerts are overdue?", "use_gemini": True},
        )
        assert ok_res.status_code == 200
        odata = ok_res.json()
        assert odata["llm_provider"] == "gemini"
        assert odata["gemini_used"] is True
        assert "Grounded Gemini synthesis" in odata["ai_interpretation"]

    get_settings.cache_clear()
