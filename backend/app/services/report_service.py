from io import BytesIO
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_intervention_report_data(intervention) -> Dict[str, Any]:
    """Compile all 6 lifecycle questions + full evidence & effectiveness into structured JSON."""
    latest_verif = intervention.ai_verifications[0] if intervention.ai_verifications else None
    latest_insp = intervention.inspections[0] if intervention.inspections else None
    open_alerts = [a for a in intervention.alerts if a.status != "resolved"]

    before_eff = next((e for e in intervention.effectiveness_measurements if e.period == "before"), None)
    after_eff = next((e for e in intervention.effectiveness_measurements if e.period == "after"), None)

    if open_alerts:
        recommended_action = open_alerts[0].recommendation or "Resolve open maintenance alert and re-verify."
    elif latest_verif:
        recommended_action = latest_verif.recommended_action
    else:
        recommended_action = "Upload post-intervention photograph and complete verification."

    return {
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "is_demo_record": intervention.is_demo,
        "executive_summary": {
            "code": intervention.code,
            "title": intervention.title,
            "status": intervention.status,
            "verification_status": intervention.verification_status,
            "severity": intervention.severity,
            "authority": intervention.responsible_authority.name if intervention.responsible_authority else "Unassigned",
        },
        "location": {
            "name": intervention.location.name,
            "road_category": intervention.location.road_category,
            "road_type": intervention.location.road_type,
            "highway_code": intervention.location.highway_code,
            "district": intervention.location.district,
            "state": intervention.location.state,
            "latitude": intervention.location.latitude,
            "longitude": intervention.location.longitude,
        },
        "original_problem": {
            "identified_hazard": intervention.identified_hazard,
            "severity": intervention.severity,
            "description": intervention.description,
            "initial_inspection_date": str(intervention.inspection_date) if intervention.inspection_date else None,
        },
        "intervention_details": {
            "intervention_type": intervention.intervention_type,
            "expected_outcome": intervention.expected_outcome,
            "expected_safety_improvement": intervention.expected_safety_improvement,
            "target_completion_date": str(intervention.target_completion_date) if intervention.target_completion_date else None,
            "actual_completion_date": str(intervention.actual_completion_date) if intervention.actual_completion_date else None,
        },
        "before_after_evidence": {
            "before_image_url": intervention.before_image_url,
            "after_image_url": intervention.after_image_url,
            "evidence_count": len(intervention.evidence_files),
            "files": [
                {
                    "id": ef.id,
                    "file_type": ef.file_type,
                    "evidence_source": ef.evidence_source,
                    "sha256_hash": ef.sha256_hash,
                    "image_quality_status": ef.image_quality_status,
                    "exif_gps_present": ef.exif_gps_present,
                    "gps_trust_note": ef.gps_trust_note,
                }
                for ef in intervention.evidence_files[:6]
            ],
        },
        "ai_verification": {
            "model_name": latest_verif.model_name if latest_verif else "Not analyzed",
            "model_version": latest_verif.model_version if latest_verif else "-",
            "verification_status": latest_verif.human_override_status or latest_verif.verification_status if latest_verif else "pending_verification",
            "confidence_score": latest_verif.confidence_score if latest_verif else None,
            "overall_condition": latest_verif.overall_condition if latest_verif else "unknown",
            "explanation": latest_verif.explanation if latest_verif else "No AI verification executed yet.",
            "requires_human_review": latest_verif.requires_human_review if latest_verif else True,
            "human_reviewed": bool(latest_verif and latest_verif.reviewed_at),
            "human_review_notes": latest_verif.human_review_notes if latest_verif else None,
            "uncertainty_flags": latest_verif.uncertainty_flags if latest_verif else [],
            "verification_layers": {
                "implementation": (latest_verif.human_override_status or latest_verif.verification_status).replace("_", " ") if latest_verif else "pending",
                "condition_estimation": f"{latest_verif.overall_condition} (visual estimate)" if latest_verif else "unknown",
                "functional_compliance": "not_established_by_imagery",
                "safety_effectiveness": "requires_controlled_speed_or_crash_study",
            },
        },
        "inspection_history": [
            {
                "id": ins.id,
                "inspection_date": str(ins.inspection_date),
                "condition": ins.condition,
                "requires_maintenance": ins.requires_maintenance,
                "weather_condition": ins.weather_condition or "unavailable",
                "lighting_condition": ins.lighting_condition or "unavailable",
                "road_condition": ins.road_condition or "unavailable",
                "evidence_provenance": ins.evidence_provenance or "unavailable",
                "notes": ins.notes,
                "findings": ins.findings,
            }
            for ins in intervention.inspections
        ],
        "current_condition": latest_insp.condition if latest_insp else (latest_verif.overall_condition if latest_verif else "unverified"),
        "outstanding_issues": [
            {"id": a.id, "severity": a.severity, "status": a.status, "title": a.title, "description": a.description}
            for a in open_alerts
        ],
        "effectiveness_analysis": {
            "before": {
                "data_source_type": before_eff.data_source_type,
                "avg_speed_kmh": before_eff.avg_speed_kmh,
                "median_speed_kmh": before_eff.median_speed_kmh,
                "p85_speed_kmh": before_eff.p85_speed_kmh,
                "violation_rate_pct": before_eff.violation_rate_pct,
                "vehicle_count": before_eff.vehicle_count,
                "study_design": before_eff.study_design,
                "control_site_name": before_eff.control_site_name,
                "weather_condition": before_eff.weather_condition,
                "enforcement_present": before_eff.enforcement_present,
                "accident_count": before_eff.accident_count,
                "near_miss_count": before_eff.near_miss_count,
                "measurement_window": before_eff.measurement_window,
            }
            if before_eff
            else None,
            "after": {
                "data_source_type": after_eff.data_source_type,
                "avg_speed_kmh": after_eff.avg_speed_kmh,
                "median_speed_kmh": after_eff.median_speed_kmh,
                "p85_speed_kmh": after_eff.p85_speed_kmh,
                "violation_rate_pct": after_eff.violation_rate_pct,
                "vehicle_count": after_eff.vehicle_count,
                "study_design": after_eff.study_design,
                "control_site_name": after_eff.control_site_name,
                "weather_condition": after_eff.weather_condition,
                "enforcement_present": after_eff.enforcement_present,
                "accident_count": after_eff.accident_count,
                "near_miss_count": after_eff.near_miss_count,
                "measurement_window": after_eff.measurement_window,
            }
            if after_eff
            else None,
            "methodology_limitation": "Speed differences reflect before/after observations only unless a matched control site and Empirical Bayes crash adjustment are completed. Visual sign/stripe detection never proves IRC functional compliance or causal safety gain.",
        },
        "recommended_action": recommended_action,
    }


def generate_intervention_pdf(intervention, upload_dir: Path) -> bytes:
    """Render a professional multi-section ReportLab PDF dossier for an intervention."""
    data = build_intervention_report_data(intervention)
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"FIXTRACE Report - {intervention.code}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "FixtraceTitle",
        parent=styles["Heading1"],
        fontSize=17,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "FixtraceSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "FixtraceH2",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=colors.HexColor("#0D9488"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "FixtraceBody",
        parent=styles["Normal"],
        fontSize=9.2,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )

    story = []
    demo_tag = " [DEMO DATA RECORD]" if data["is_demo_record"] else ""
    story.append(Paragraph(f"FIXTRACE INTERVENTION ACCOUNTABILITY REPORT{demo_tag}", title_style))
    story.append(
        Paragraph(
            f"Intervention ID: <b>{data['executive_summary']['code']}</b> | Generated: {data['generated_at']}",
            subtitle_style,
        )
    )

    # 1. Executive Summary Table
    story.append(Paragraph("1. Executive Summary & Location", h2_style))
    summary_rows = [
        ["Title", data["executive_summary"]["title"]],
        ["Location", f"{data['location']['name']} ({data['location']['road_category']} - {data['location']['road_type']})"],
        ["GPS Coordinates", f"{data['location']['latitude']:.5f}, {data['location']['longitude']:.5f}"],
        ["Authority", data["executive_summary"]["authority"]],
        ["Lifecycle Status", data["executive_summary"]["status"].replace("_", " ").title()],
        ["Verification Status", data["executive_summary"]["verification_status"].replace("_", " ").title()],
        ["Current Condition", str(data["current_condition"]).replace("_", " ").title()],
    ]
    t = Table(summary_rows, colWidths=[45 * mm, 130 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(t)

    # 2. Original Problem & Proposed Intervention
    story.append(Paragraph("2. Original Road Safety Problem & Proposed Intervention", h2_style))
    story.append(
        Paragraph(
            f"<b>Identified Hazard:</b> {data['original_problem']['identified_hazard']} (Severity: {data['original_problem']['severity'].upper()})<br/>"
            f"<b>Description:</b> {data['original_problem']['description'] or 'N/A'}<br/>"
            f"<b>Intervention Type:</b> {data['intervention_details']['intervention_type'].replace('_', ' ').title()}<br/>"
            f"<b>Expected Outcome:</b> {data['intervention_details']['expected_outcome']}",
            body_style,
        )
    )

    # 3. Before & After Photographic Evidence (embed local files if present)
    story.append(Paragraph("3. Photographic Evidence", h2_style))
    img_cells = []
    for label, url in [("Before Photograph", data["before_after_evidence"]["before_image_url"]), ("After Photograph", data["before_after_evidence"]["after_image_url"])]:
        if url and url.startswith("/api/uploads/"):
            fname = url.replace("/api/uploads/", "")
            fpath = upload_dir / fname
            if fpath.exists():
                try:
                    img_cells.append([Paragraph(f"<b>{label}</b>", body_style), RLImage(str(fpath), width=78 * mm, height=52 * mm)])
                    continue
                except Exception:
                    pass
        img_cells.append([Paragraph(f"<b>{label}</b>", body_style), Paragraph("No image file attached.", body_style)])

    if img_cells:
        img_table = Table([[img_cells[0][0], img_cells[1][0]], [img_cells[0][1], img_cells[1][1]]], colWidths=[85 * mm, 85 * mm])
        img_table.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(img_table)

    # 4. AI Verification Results
    story.append(Paragraph("4. AI Verification & Responsible Review", h2_style))
    ai = data["ai_verification"]
    conf_str = f"{ai['confidence_score']:.2f}" if ai["confidence_score"] is not None else "N/A"
    story.append(
        Paragraph(
            f"<b>Model:</b> {ai['model_name']} ({ai['model_version']})<br/>"
            f"<b>Status:</b> {ai['verification_status'].replace('_', ' ').title()} | <b>Confidence:</b> {conf_str} | "
            f"<b>Human Review Required:</b> {'Yes' if ai['requires_human_review'] else 'No'}<br/>"
            f"<b>Analysis:</b> {ai['explanation']}<br/>"
            f"<b>Human Review Notes:</b> {ai['human_review_notes'] or 'Pending or none recorded.'}",
            body_style,
        )
    )

    # 5. Inspection History
    story.append(Paragraph("5. Inspection History", h2_style))
    if data["inspection_history"]:
        insp_rows = [["Date", "Condition", "Maint. Req", "Notes"]]
        for ins in data["inspection_history"][:8]:
            insp_rows.append(
                [
                    ins["inspection_date"],
                    ins["condition"].title(),
                    "Yes" if ins["requires_maintenance"] else "No",
                    (ins["notes"] or "-")[:90],
                ]
            )
        it = Table(insp_rows, colWidths=[26 * mm, 28 * mm, 22 * mm, 99 * mm])
        it.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(it)
    else:
        story.append(Paragraph("No follow-up field inspections recorded yet.", body_style))

    # 6. Effectiveness Analysis
    story.append(Paragraph("6. Speed & Safety Effectiveness Measurements", h2_style))
    eff = data["effectiveness_analysis"]
    if eff["before"] or eff["after"]:
        eff_rows = [["Period", "Source Type", "Avg Speed", "85th %ile Speed", "Violation %", "Accidents / Near-Miss"]]
        for p_label, rec in [("Before", eff["before"]), ("After", eff["after"])]:
            if rec:
                eff_rows.append(
                    [
                        p_label,
                        rec["data_source_type"].upper(),
                        f"{rec['avg_speed_kmh']} km/h" if rec["avg_speed_kmh"] is not None else "N/A",
                        f"{rec['p85_speed_kmh']} km/h" if rec["p85_speed_kmh"] is not None else "N/A",
                        f"{rec['violation_rate_pct']}%" if rec["violation_rate_pct"] is not None else "N/A",
                        f"{rec['accident_count'] if rec['accident_count'] is not None else 'N/A'} / {rec['near_miss_count'] if rec['near_miss_count'] is not None else 'N/A'}",
                    ]
                )
        et = Table(eff_rows, colWidths=[20 * mm, 26 * mm, 27 * mm, 32 * mm, 26 * mm, 44 * mm])
        et.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(et)
    else:
        story.append(Paragraph("Effectiveness speed/crash observations are currently UNAVAILABLE for this site.", body_style))

    # 7. Outstanding Issues & Recommendation
    story.append(Paragraph("7. Outstanding Issues & Recommended Next Action", h2_style))
    if data["outstanding_issues"]:
        for issue in data["outstanding_issues"]:
            story.append(Paragraph(f"- [{issue['severity'].upper()}] {issue['title']}: {issue['description']}", body_style))
        story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Recommended Next Action:</b> {data['recommended_action']}", body_style))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<b>Data Provenance &amp; Responsible Reporting Limitations:</b> "
            "Records marked DEMO DATA represent synthetic pilot demonstrations, not official MoRTH/NHAI statistics. "
            "AI detection scores reflect visual pattern cues and do not establish IRC functional compliance (retroreflectivity, illumination lux, structural integrity) or causal safety effectiveness. "
            "EXIF GPS fields, when recorded prior to privacy stripping, are device-supplied and not tamper-proof.",
            body_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()


def build_authority_summary_data(interventions, alerts) -> Dict[str, Any]:
    """Build portfolio-level Road Authority Pilot Summary report payload."""
    from datetime import date

    today = date.today()
    total = len(interventions)
    verified = sum(1 for i in interventions if i.verification_status == "verified_visually")
    pending_verif = sum(
        1
        for i in interventions
        if i.verification_status in ("pending_verification", "partially_verified", "requires_human_inspection")
    )
    deteriorated = sum(
        1
        for i in interventions
        if i.status == "maintenance_required" or i.verification_status in ("damaged", "not_detected")
    )
    open_alerts = [a for a in alerts if a.status != "resolved"]
    overdue_inspections = sum(
        1 for i in interventions if i.next_inspection_due and i.next_inspection_due < today and i.status != "closed"
    )
    inspected_sites = sum(1 for i in interventions if len(i.inspections) > 0)
    inspection_compliance_pct = round((inspected_sites / total) * 100.0, 1) if total else 0.0

    locations_summary = []
    for i in interventions:
        latest_insp = i.inspections[0] if i.inspections else None
        before_eff = next((e for e in i.effectiveness_measurements if e.period == "before"), None)
        after_eff = next((e for e in i.effectiveness_measurements if e.period == "after"), None)
        locations_summary.append(
            {
                "id": i.id,
                "code": i.code,
                "title": i.title,
                "location_name": i.location.name if i.location else "Unknown",
                "road_category": i.location.road_category if i.location else "Unknown",
                "intervention_type": i.intervention_type,
                "status": i.status,
                "verification_status": i.verification_status,
                "latest_condition": latest_insp.condition if latest_insp else "no_inspection",
                "evidence_count": len(i.evidence_files),
                "inspections_count": len(i.inspections),
                "open_alerts_count": sum(1 for a in i.alerts if a.status != "resolved"),
                "speed_summary": (
                    f"{before_eff.avg_speed_kmh} -> {after_eff.avg_speed_kmh} km/h ({after_eff.data_source_type.upper()})"
                    if before_eff and after_eff and before_eff.avg_speed_kmh is not None and after_eff.avg_speed_kmh is not None
                    else "Unavailable"
                ),
                "is_demo": i.is_demo,
            }
        )

    demo_count = sum(1 for i in interventions if i.is_demo)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "pilot_theme": "Safer Speeds on Rural Roads and Highways",
        "contains_demo_data": demo_count > 0,
        "demo_record_count": demo_count,
        "summary": {
            "total_interventions": total,
            "verified_implementations": verified,
            "pending_verification": pending_verif,
            "deteriorated_infrastructure": deteriorated,
            "maintenance_backlog_count": len(open_alerts),
            "overdue_inspections": overdue_inspections,
            "inspection_compliance_pct": inspection_compliance_pct,
        },
        "maintenance_backlog": [
            {
                "id": a.id,
                "intervention_code": a.intervention.code if a.intervention else None,
                "severity": a.severity,
                "status": a.status,
                "title": a.title,
                "recommendation": a.recommendation,
                "is_demo": a.is_demo,
            }
            for a in open_alerts
        ],
        "locations_summary": locations_summary,
        "provenance_and_limitations": [
            "Synthetic demonstration corridors are explicitly tagged DEMO DATA and separated from measured field deployments.",
            "Visual AI detections identify candidate signage/road features but do not establish IRC functional compliance or structural adequacy.",
            "Before/after speed observations are descriptive unless paired with matched control corridors and Empirical Bayes crash analysis.",
        ],
    }


def generate_authority_summary_pdf(interventions, alerts) -> bytes:
    """Render a multi-section Road Authority Pilot Portfolio PDF report."""
    payload = build_authority_summary_data(interventions, alerts)
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="FIXTRACE Authority Pilot Summary Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("AuthTitle", parent=styles["Heading1"], fontSize=16, textColor=colors.HexColor("#0F172A"), spaceAfter=4)
    h2_style = ParagraphStyle("AuthH2", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#0D9488"), spaceBefore=9, spaceAfter=4)
    body_style = ParagraphStyle("AuthBody", parent=styles["Normal"], fontSize=8.8, leading=12.5, textColor=colors.HexColor("#1E293B"))

    story = []
    demo_label = " [CONTAINS DEMO DATA]" if payload["contains_demo_data"] else ""
    story.append(Paragraph(f"FIXTRACE ROAD AUTHORITY PILOT SUMMARY REPORT{demo_label}", title_style))
    story.append(Paragraph(f"Theme: {payload['pilot_theme']} | Generated: {payload['generated_at']}", body_style))

    s = payload["summary"]
    story.append(Paragraph("1. Portfolio Status & Inspection Compliance", h2_style))
    kpi_rows = [
        ["Total Registered Interventions", str(s["total_interventions"]), "Visually Verified", str(s["verified_implementations"])],
        ["Pending Verification", str(s["pending_verification"]), "Deteriorated / Flagged", str(s["deteriorated_infrastructure"])],
        ["Open Maintenance Backlog", str(s["maintenance_backlog_count"]), "Inspection Compliance", f"{s['inspection_compliance_pct']}% ({s['overdue_inspections']} overdue)"],
    ]
    kt = Table(kpi_rows, colWidths=[48 * mm, 42 * mm, 48 * mm, 42 * mm])
    kt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(kt)

    story.append(Paragraph("2. Corridor & Location Implementation Register", h2_style))
    loc_rows = [["Code", "Location", "Type", "Verification", "Condition", "Speed (Avg)"]]
    for loc in payload["locations_summary"][:25]:
        loc_rows.append([
            loc["code"],
            loc["location_name"][:28],
            loc["intervention_type"].replace("_", " ")[:18],
            loc["verification_status"].replace("_", " ")[:18],
            loc["latest_condition"].replace("_", " ")[:14],
            loc["speed_summary"][:24],
        ])
    lt = Table(loc_rows, colWidths=[18 * mm, 44 * mm, 28 * mm, 32 * mm, 24 * mm, 34 * mm])
    lt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 3.5),
    ]))
    story.append(lt)

    story.append(Paragraph("3. Maintenance Backlog", h2_style))
    if payload["maintenance_backlog"]:
        for b in payload["maintenance_backlog"][:10]:
            story.append(Paragraph(f"- <b>[{b['severity'].upper()}]</b> {b['intervention_code']}: {b['title']} ({b['status']})", body_style))
    else:
        story.append(Paragraph("No open maintenance alerts.", body_style))

    story.append(Paragraph("4. Data Provenance & Methodological Limitations", h2_style))
    for note in payload["provenance_and_limitations"]:
        story.append(Paragraph(f"- {note}", body_style))

    doc.build(story)
    return buffer.getvalue()
