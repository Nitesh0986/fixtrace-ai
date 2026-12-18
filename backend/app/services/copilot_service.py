from datetime import date, datetime, timezone
from io import BytesIO
import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.alert import MaintenanceAlert
from app.models.effectiveness import EffectivenessMeasurement
from app.models.evidence import AIVerification, EvidenceFile
from app.models.inspection import Inspection
from app.models.intervention import Intervention
from app.models.user import User
from app.schemas.copilot import (
    CopilotDecisionReport,
    CopilotRecommendation,
    CopilotRecordRef,
    CopilotResponse,
)
from app.services.geospatial_service import compute_risk_prioritization_score

logger = logging.getLogger("fixtrace.copilot")

RESPONSIBLE_AI_NOTICE = (
    "AI Copilot Notice: Responses distinguish verified FIXTRACE database facts from AI interpretation. "
    "AI suggestions require authorized human approval. FIXTRACE never certifies road safety, never approves "
    "interventions automatically, never deletes audit trails, and never invents unrecorded telemetry."
)

ROLE_SCOPE_MAP = {
    "admin": "System-level oversight across all interventions, verification backlogs, alerts, and audit completeness.",
    "authority": "Road safety authority oversight: verification approvals, inspection compliance, and maintenance escalation.",
    "inspector": "Field inspection focus: evidence quality, overdue inspections, and visual verification gaps.",
    "maintenance": "Maintenance operations focus: open/assigned repair alerts, deteriorated assets, and crew worklists.",
    "evaluator": "Independent read-only evaluation: effectiveness completeness, provenance audits, and analytical summaries.",
}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _alert_age_days(alert: MaintenanceAlert) -> int:
    if not alert.created_at:
        return 0
    ca = alert.created_at if alert.created_at.tzinfo else alert.created_at.replace(tzinfo=timezone.utc)
    return max(0, (_utc_now() - ca).days)


def _load_full_context(db: Session) -> List[Intervention]:
    return (
        db.query(Intervention)
        .options(
            joinedload(Intervention.location),
            joinedload(Intervention.responsible_authority),
            joinedload(Intervention.inspections),
            joinedload(Intervention.evidence_files),
            joinedload(Intervention.ai_verifications),
            joinedload(Intervention.alerts).joinedload(MaintenanceAlert.assigned_to),
            joinedload(Intervention.effectiveness_measurements),
        )
        .order_by(Intervention.id)
        .all()
    )


def _post_gemini(url: str, body: Dict[str, Any]) -> Dict[str, Any]:
    with httpx.Client(timeout=12.0) as client:
        resp = client.post(url, json=body)
        resp.raise_for_status()
        return resp.json()


def _call_gemini_grounded(
    grounded_facts: List[str],
    missing_info: List[str],
    question: str,
    role: str,
    use_gemini: bool = True,
) -> Tuple[Optional[str], bool, Optional[str]]:
    """
    Call Gemini API strictly grounded in retrieved DB facts with timeout & 1 retry.
    Returns: (interpretation_text_or_None, gemini_used, fallback_reason)
    """
    if not use_gemini:
        return None, False, "Gemini synthesis disabled by request; using deterministic DB engine."

    settings = get_settings()
    if not settings.GEMINI_API_KEY:
        return None, False, "GEMINI_API_KEY not configured; using deterministic DB rule engine."

    system_prompt = (
        "You are FIXTRACE AI Copilot for road safety decision support. "
        "CRITICAL RULES: "
        "1) Rely ONLY on the VERIFIED_FACTS and MISSING_INFO provided below. "
        "2) NEVER invent intervention codes, dates, locations, speeds, crash counts, or model confidence values. "
        "3) NEVER declare a road safe or compliant because an object was visually detected. "
        "4) Respond ONLY as valid JSON: {\"ai_interpretation\": string}. Keep it concise (2-4 sentences)."
    )
    payload_text = json.dumps(
        {
            "user_role": role,
            "question": question,
            "verified_facts": grounded_facts[:18],
            "missing_info": missing_info[:10],
        },
        ensure_ascii=True,
    )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    body = {
        "contents": [{"parts": [{"text": system_prompt}, {"text": payload_text}]}],
        "generationConfig": {"temperature": 0.15, "responseMimeType": "application/json"},
    }

    last_err = "unknown_error"
    for attempt in range(2):
        try:
            raw = _post_gemini(url, body)
            txt = raw["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(txt)
            interp = str(parsed.get("ai_interpretation", "")).strip()
            if interp:
                return interp, True, None
            last_err = "empty_gemini_interpretation"
        except Exception as exc:
            last_err = f"{type(exc).__name__}: {exc}"
            logger.warning("Gemini Copilot attempt %d failed: %s", attempt + 1, last_err)

    return None, False, f"Gemini unavailable ({last_err}); deterministic DB rule engine active."


def _classify_intent(question: str, interventions: List[Intervention]) -> Tuple[str, Optional[Intervention]]:
    q = question.lower().strip()

    # Direct intervention code match (e.g. INT-001)
    code_match = re.search(r"\bint[-_\s]?(\d{3})\b", q, re.IGNORECASE)
    if code_match:
        target_code = f"INT-{code_match.group(1)}"
        matched = next((i for i in interventions if i.code.upper() == target_code), None)
        if "history" in q or "inspection" in q or "summar" in q:
            return "road_history", matched
        return "road_history", matched

    # Location keyword match
    location_matched = None
    for i in interventions:
        loc_name = (i.location.name if i.location else "").lower()
        hw = (i.location.highway_code or "").lower() if i.location else ""
        dist = (i.location.district or "").lower() if i.location else ""
        tokens = [t for t in re.split(r"[^a-z0-9]+", loc_name) if len(t) >= 5]
        if (hw and len(hw) >= 3 and hw in q) or (dist and dist in q) or any(tok in q for tok in tokens):
            location_matched = i
            break

    if ("summar" in q or "history" in q) and location_matched:
        return "road_history", location_matched
    if "deteriorat" in q and ("verified" in q or "subsequent" in q or "later" in q):
        return "deteriorated_after_verification", None
    if ("overdue" in q and "alert" in q) or ("pending" in q and "alert" in q):
        return "overdue_alerts", None
    if ("incomplete" in q and "evidence" in q) or "missing photo" in q or "missing image" in q:
        return "incomplete_evidence", None
    if "insufficient" in q or ("unverified" in q and "evidence" in q) or "verification evidence" in q:
        return "insufficient_verification", None
    if "pending maintenance" in q or ("maintenance" in q and ("summar" in q or "work" in q or "activit" in q)):
        return "pending_maintenance", None
    if ("missing" in q or "needed" in q or "before evaluating" in q) and ("effectiveness" in q or "speed" in q or "impact" in q):
        return "missing_effectiveness_data", None
    if "immediate" in q or "urgent" in q or ("human" in q and "inspection" in q):
        return "immediate_inspection", None
    if "overdue" in q and "inspection" in q:
        return "immediate_inspection", None
    if "history" in q or "summar" in q:
        return "road_history", location_matched

    return "general_overview", location_matched


def _build_record_ref(item: Intervention, detail: str) -> CopilotRecordRef:
    latest_insp = item.inspections[0] if item.inspections else None
    open_alerts = sum(1 for a in item.alerts if a.status != "resolved")
    prio = compute_risk_prioritization_score(item, latest_insp, open_alerts)
    refs = [f"EV-{ev.id} ({ev.file_type})" for ev in item.evidence_files[:3]]
    return CopilotRecordRef(
        intervention_id=item.id,
        code=item.code,
        title=item.title,
        location=item.location.name if item.location else "Unknown",
        status=item.status,
        verification_status=item.verification_status,
        priority_tier=prio["priority_tier"],
        priority_score=prio["priority_score"],
        detail=detail,
        evidence_refs=refs,
    )


def _missing_info_for_item(item: Intervention) -> List[str]:
    gaps: List[str] = []
    if not item.before_image_url:
        gaps.append(f"{item.code}: Missing baseline before-intervention photograph.")
    if not item.after_image_url:
        gaps.append(f"{item.code}: Missing post-intervention after photograph.")
    if not item.inspections:
        gaps.append(f"{item.code}: No follow-up field inspection recorded.")
    elif any(
        (ins.weather_condition in (None, "unavailable") or ins.lighting_condition in (None, "unavailable"))
        for ins in item.inspections[:1]
    ):
        gaps.append(f"{item.code}: Latest inspection omits weather or lighting metadata.")

    eff_before = [e for e in item.effectiveness_measurements if e.period == "before"]
    eff_after = [e for e in item.effectiveness_measurements if e.period == "after"]
    if not eff_before or not eff_after:
        gaps.append(f"{item.code}: Complete measured before/after speed telemetry unavailable.")
    elif all(e.data_source_type != "measured" for e in item.effectiveness_measurements):
        gaps.append(f"{item.code}: Speed data is tagged DEMO/UNAVAILABLE, not measured field counts.")
    elif all(not e.control_site_name for e in item.effectiveness_measurements):
        gaps.append(f"{item.code}: No matched control corridor speed survey logged for causal adjustment.")

    return gaps


def _role_recommendations(role: str, recs: List[CopilotRecommendation]) -> List[CopilotRecommendation]:
    if role == "evaluator":
        return [
            CopilotRecommendation(
                action=f"[Evaluator Audit Note] Recommend authority review: {r.action}",
                responsible_roles=["authority", "admin"],
                requires_human_approval=True,
                rationale=f"Read-only evaluator observation: {r.rationale}",
            )
            for r in recs
        ]
    return recs


def answer_copilot_query(
    db: Session,
    current_user: User,
    question: str,
    intervention_id: Optional[int] = None,
    use_gemini: bool = True,
) -> CopilotResponse:
    interventions = _load_full_context(db)
    today = date.today()
    role = current_user.role
    role_scope = ROLE_SCOPE_MAP.get(role, ROLE_SCOPE_MAP["evaluator"])

    # If maintenance role, focus operational ordering on assigned work and maintenance items first
    scoped_items = interventions
    if role == "maintenance":
        assigned_first = sorted(
            interventions,
            key=lambda i: (
                0 if any(a.assigned_to_id == current_user.id and a.status != "resolved" for a in i.alerts) else 1,
                0 if any(a.status != "resolved" for a in i.alerts) else 1,
                i.id,
            ),
        )
        scoped_items = assigned_first

    explicit_target = (
        next((i for i in interventions if i.id == intervention_id), None)
        if intervention_id is not None
        else None
    )
    intent, matched_target = _classify_intent(question, interventions)
    target_item = explicit_target or matched_target

    facts: List[str] = []
    missing_info: List[str] = []
    records: List[CopilotRecordRef] = []
    recs: List[CopilotRecommendation] = []
    det_interp = ""
    uncertainty = "Grounded exclusively in FIXTRACE SQL records. Visual cues never establish IRC functional compliance or safety impact."

    if target_item and intent == "road_history":
        facts.append(
            f"{target_item.code} ({target_item.title}) at {target_item.location.name if target_item.location else 'Unknown'} "
            f"[{target_item.location.road_category if target_item.location else 'Unknown'}] is currently '{target_item.status}' "
            f"with verification '{target_item.verification_status}'."
        )
        for ins in target_item.inspections:
            facts.append(
                f"Inspection {ins.inspection_date}: condition='{ins.condition}', weather='{ins.weather_condition or 'unavailable'}', "
                f"lighting='{ins.lighting_condition or 'unavailable'}', notes='{ins.notes or 'none'}'."
            )
        for al in target_item.alerts:
            facts.append(
                f"Alert #{al.id} [{al.severity}/{al.status}]: {al.title} (age {_alert_age_days(al)}d)."
            )
        if not target_item.inspections:
            missing_info.append(f"{target_item.code}: Zero follow-up inspections exist in the database.")
        missing_info.extend(_missing_info_for_item(target_item))
        records.append(
            _build_record_ref(
                target_item,
                f"{len(target_item.inspections)} inspection(s), {len(target_item.evidence_files)} evidence file(s), {sum(1 for a in target_item.alerts if a.status != 'resolved')} open alert(s)",
            )
        )
        det_interp = (
            f"Retrieved chronological history for {target_item.code}: {len(target_item.inspections)} field inspection(s) "
            f"and {len(target_item.ai_verifications)} AI verification record(s). "
            + (
                f"Latest inspection condition is '{target_item.inspections[0].condition}'."
                if target_item.inspections
                else "No field inspection has been logged yet."
            )
        )
        recs.append(
            CopilotRecommendation(
                action=f"Review {target_item.code} evidence & verification status and schedule follow-up check if condition is impaired.",
                responsible_roles=["authority", "inspector"],
                rationale=det_interp,
            )
        )

    elif intent == "deteriorated_after_verification":
        flagged = []
        for i in scoped_items:
            was_verified = i.verification_status == "verified_visually" or any(
                (v.human_override_status == "verified_visually" or v.verification_status == "verified_visually")
                for v in i.ai_verifications
            )
            subsequent_bad = (
                i.status == "maintenance_required"
                or i.verification_status == "damaged"
                or any(ins.condition in ("deteriorated", "damaged", "missing", "obstructed") for ins in i.inspections[:1])
            )
            if was_verified and subsequent_bad:
                flagged.append(i)
            elif subsequent_bad and not flagged:
                # Track currently deteriorated even if partial verification
                pass

        for i in flagged:
            latest_cond = i.inspections[0].condition if i.inspections else i.verification_status
            facts.append(
                f"{i.code} ({i.title}) had prior visual verification record(s) but now shows status='{i.status}' / latest condition='{latest_cond}'."
            )
            records.append(_build_record_ref(i, f"Prior verified -> current condition: {latest_cond}"))

        if not flagged:
            facts.append("Zero interventions currently show a transition from fully verified_visually to damaged/deteriorated.")
            other_bad = [
                i for i in scoped_items
                if i.status == "maintenance_required"
                or any(ins.condition in ("deteriorated", "damaged", "missing") for ins in i.inspections[:1])
            ]
            for i in other_bad[:4]:
                facts.append(f"{i.code} shows deterioration/damage without prior full verification (status='{i.status}').")
                records.append(_build_record_ref(i, f"Current condition flagged: {i.inspections[0].condition if i.inspections else i.status}"))

        missing_info.append("Longitudinal retroreflectivity / physical sign-legibility measurements are not stored for night-time visibility decay.")
        det_interp = (
            f"Identified {len(flagged)} previously verified corridor(s) exhibiting subsequent physical deterioration or damage. "
            "Visual deterioration requires on-site contractor remediation and re-verification."
        )
        recs.append(
            CopilotRecommendation(
                action="Assign maintenance teams to deteriorated verified corridors and schedule post-repair photo re-verification.",
                responsible_roles=["authority", "maintenance"],
                rationale="Prevent prolonged safety countermeasure outage after initial implementation sign-off.",
            )
        )

    elif intent == "overdue_alerts":
        overdue_alerts: List[Tuple[MaintenanceAlert, int, Intervention]] = []
        for i in scoped_items:
            for a in i.alerts:
                if a.status == "resolved":
                    continue
                age_d = _alert_age_days(a)
                insp_overdue = bool(i.next_inspection_due and i.next_inspection_due < today)
                if age_d >= 7 or insp_overdue or a.status == "open":
                    overdue_alerts.append((a, age_d, i))

        seen_codes = set()
        for a, age_d, i in overdue_alerts:
            facts.append(
                f"Alert #{a.id} for {i.code}: '{a.title}' [severity={a.severity}, status={a.status}, age={age_d}d, "
                f"assigned={a.assigned_to.full_name if a.assigned_to else 'Unassigned'}]."
            )
            if i.code not in seen_codes:
                seen_codes.add(i.code)
                records.append(_build_record_ref(i, f"Alert #{a.id} ({a.severity}, {a.status}, age {age_d}d)"))
        if not overdue_alerts:
            facts.append("All maintenance alerts are currently resolved.")
        missing_info.append("Contractor SLA target repair completion dates are not tracked per alert beyond initial intervention schedule.")
        det_interp = f"Found {len(overdue_alerts)} unresolved maintenance alert(s) needing triage or overdue follow-up review."
        recs.append(
            CopilotRecommendation(
                action="Escalate unassigned high/critical open alerts and verify repair completion photographs before resolving.",
                responsible_roles=["authority", "maintenance"],
                rationale="Unassigned or aged alerts leave hazardous road locations unmitigated.",
            )
        )

    elif intent == "incomplete_evidence":
        incomplete = []
        for i in scoped_items:
            gaps = []
            if not i.before_image_url:
                gaps.append("missing before photo")
            if not i.after_image_url:
                gaps.append("missing after photo")
            low_q = [e for e in i.evidence_files if e.image_quality_status in ("low_light", "blurry", "overexposed")]
            if low_q:
                gaps.append(f"{len(low_q)} low-quality photo(s)")
            if gaps:
                incomplete.append((i, gaps))
                facts.append(f"{i.code} ({i.title}): {', '.join(gaps)}.")
                records.append(_build_record_ref(i, f"Gaps: {', '.join(gaps)}"))
        if not incomplete:
            facts.append("All registered interventions currently have both before and after photos with adequate image quality.")
        missing_info.append("Daylight front-facing captures are missing wherever before/after gaps are flagged above.")
        det_interp = f"{len(incomplete)} intervention(s) have incomplete or quality-flagged photographic evidence requiring field recapture."
        recs.append(
            CopilotRecommendation(
                action="Dispatch field inspector to capture clear daylight before/after photographs for flagged corridors.",
                responsible_roles=["inspector", "authority"],
                rationale="Missing or low-quality frames prevent reliable visual verification.",
            )
        )

    elif intent == "insufficient_verification":
        unverif = [
            i for i in scoped_items
            if i.verification_status in ("pending_verification", "partially_verified", "not_detected", "requires_human_inspection")
            or any(v.requires_human_review and v.reviewed_at is None for v in i.ai_verifications[:1])
        ]
        for i in unverif:
            latest_v = i.ai_verifications[0] if i.ai_verifications else None
            conf = f"{round(latest_v.confidence_score * 100)}%" if latest_v else "no AI run"
            facts.append(
                f"{i.code} ({i.title}): verification_status='{i.verification_status}', latest AI confidence={conf}, "
                f"human_review_pending={bool(latest_v and latest_v.requires_human_review and not latest_v.reviewed_at)}."
            )
            records.append(_build_record_ref(i, f"Verification: {i.verification_status.replace('_', ' ')} ({conf})"))
        missing_info.append("Unvalidated model weights cannot certify infrastructure alone; human authority sign-off is incomplete on listed corridors.")
        det_interp = f"{len(unverif)} intervention(s) lack sufficient verification or still await authorized human review."
        recs.append(
            CopilotRecommendation(
                action="Conduct human-in-the-loop review in AI Verification Center or request sharper post-intervention evidence.",
                responsible_roles=["authority", "inspector"],
                rationale="Prevents unverified works from being treated as completed.",
            )
        )

    elif intent == "pending_maintenance":
        open_alerts = [
            (a, i)
            for i in scoped_items
            for a in i.alerts
            if a.status != "resolved"
        ]
        if role == "maintenance":
            open_alerts.sort(key=lambda pair: (0 if pair[0].assigned_to_id == current_user.id else 1, -_alert_age_days(pair[0])))
        for a, i in open_alerts:
            assignee = a.assigned_to.full_name if a.assigned_to else "Unassigned"
            facts.append(
                f"{i.code} — Alert #{a.id} [{a.severity.upper()} / {a.status}]: {a.title} (Assigned: {assignee}; Rec: {a.recommendation or 'N/A'})."
            )
            records.append(_build_record_ref(i, f"{a.severity.upper()} alert ({a.status}) -> {assignee}"))
        if not open_alerts:
            facts.append("There are no pending or open maintenance alerts in the database.")
        missing_info.append("Material availability and field repair crew dispatch timestamps are external to FIXTRACE.")
        det_interp = f"Active maintenance queue contains {len(open_alerts)} unresolved alert(s) across {len({i.code for _, i in open_alerts})} corridor(s)."
        recs.append(
            CopilotRecommendation(
                action="Prioritize critical/high open maintenance alerts and attach repair proof images prior to alert closure.",
                responsible_roles=["maintenance", "authority"],
                rationale="Ensures closed alerts correspond to verifiable physical repairs.",
            )
        )

    elif intent == "missing_effectiveness_data":
        gaps_list = []
        for i in scoped_items:
            b = next((e for e in i.effectiveness_measurements if e.period == "before"), None)
            a = next((e for e in i.effectiveness_measurements if e.period == "after"), None)
            issues = []
            if not b or b.avg_speed_kmh is None:
                issues.append("missing baseline before speed")
            if not a or a.avg_speed_kmh is None:
                issues.append("missing follow-up after speed")
            if b and b.data_source_type != "measured":
                issues.append(f"before source is '{b.data_source_type}' (not measured)")
            if a and a.data_source_type != "measured":
                issues.append(f"after source is '{a.data_source_type}' (not measured)")
            if (b and not b.control_site_name) and (a and not a.control_site_name):
                issues.append("no matched control corridor")
            if issues:
                gaps_list.append((i, issues))
                facts.append(f"{i.code}: {', '.join(issues)}.")
                records.append(_build_record_ref(i, f"Missing: {', '.join(issues[:2])}"))
        missing_info.extend(
            [
                "Free-flow sample sizes (n >= 300), heavy-vehicle mix, and matched control-site measurements are required before causal speed evaluation.",
                "Multi-year crash history and Empirical Bayes safety performance functions are required before estimating crash reductions.",
            ]
        )
        det_interp = (
            f"All {len(gaps_list)} reviewed site(s) still require complete field-measured before/after speed surveys "
            "or matched control corridors before drawing causal effectiveness conclusions."
        )
        recs.append(
            CopilotRecommendation(
                action="Collect 14-day radar/tube speed surveys at both treatment and untreated control corridors under matching weather/time windows.",
                responsible_roles=["inspector", "authority", "evaluator"],
                rationale="Simple before-after differences or demo rows cannot establish causal safety effectiveness.",
            )
        )

    elif intent == "immediate_inspection":
        scored = []
        for i in scoped_items:
            latest_insp = i.inspections[0] if i.inspections else None
            open_al = sum(1 for a in i.alerts if a.status != "resolved")
            scored.append((i, compute_risk_prioritization_score(i, latest_insp, open_al)))
        scored.sort(key=lambda pair: pair[1]["priority_score"], reverse=True)

        urgent = [
            (i, p) for i, p in scored
            if p["priority_score"] >= 50
            or i.verification_status in ("requires_human_inspection", "not_detected", "damaged")
            or (i.next_inspection_due and i.next_inspection_due < today and i.status != "closed")
        ]
        for i, p in urgent[:8]:
            facts.append(
                f"{i.code} ({i.title}) scored {p['priority_score']}/100 ({p['priority_tier']}): {'; '.join(p['reasons'])}."
            )
            records.append(
                CopilotRecordRef(
                    intervention_id=i.id,
                    code=i.code,
                    title=i.title,
                    location=i.location.name if i.location else "Unknown",
                    status=i.status,
                    verification_status=i.verification_status,
                    priority_tier=p["priority_tier"],
                    priority_score=p["priority_score"],
                    detail=p["recommended_next_inspection"],
                    evidence_refs=[f"EV-{ev.id} ({ev.file_type})" for ev in i.evidence_files[:2]],
                )
            )
        missing_info.append("Traffic exposure values use categorical estimates where hourly VPH radar counts are unavailable.")
        det_interp = (
            f"Rule-based prioritization identified {len(urgent)} corridor(s) needing immediate or high-priority human inspection "
            "based on severity, verification uncertainty, condition, and overdue inspection status."
        )
        recs.append(
            CopilotRecommendation(
                action="Authorize field inspection dispatch for Immediate Priority corridors first.",
                responsible_roles=["authority", "inspector"],
                rationale="Heuristic priority ranking indicates unresolved defects or missing visual proof.",
            )
        )

    else:
        # General overview OR ambiguous query without direct match
        verified_n = sum(1 for i in scoped_items if i.verification_status == "verified_visually")
        open_alerts_n = sum(sum(1 for a in i.alerts if a.status != "resolved") for i in scoped_items)
        overdue_n = sum(1 for i in scoped_items if i.next_inspection_due and i.next_inspection_due < today and i.status != "closed")
        facts.append(
            f"Database contains {len(scoped_items)} interventions: {verified_n} visually verified, "
            f"{open_alerts_n} open maintenance alert(s), and {overdue_n} overdue scheduled inspection(s)."
        )
        if any(tok in question.lower() for tok in ("int-", "corridor", "highway", "road")) and not target_item:
            missing_info.append(
                "No exact matching corridor code or location name was found in FIXTRACE records for your query; showing portfolio summary instead without inventing a site."
            )
        scored = [
            (i, compute_risk_prioritization_score(i, i.inspections[0] if i.inspections else None, sum(1 for a in i.alerts if a.status != "resolved")))
            for i in scoped_items
        ]
        scored.sort(key=lambda pair: pair[1]["priority_score"], reverse=True)
        for i, p in scored[:4]:
            records.append(
                _build_record_ref(i, f"Priority {p['priority_score']}/100 ({p['priority_tier']})")
            )
        det_interp = (
            "Operational portfolio summary retrieved from live SQL tables. Specify an intervention code (e.g. INT-001) "
            "or ask about immediate inspections, overdue alerts, deteriorated assets, incomplete evidence, or missing speed data."
        )
        recs.append(
            CopilotRecommendation(
                action="Select a specific corridor or priority alert to review photographic evidence before approval.",
                responsible_roles=["authority", "inspector", "maintenance"],
                rationale="Portfolio metrics aggregate both field and clearly tagged demo records.",
            )
        )

    if any(i.is_demo for i in scoped_items):
        facts.append("Note: Portfolio includes synthetic fixtures explicitly marked DEMO DATA.")

    llm_interp, gemini_used, fallback_reason = _call_gemini_grounded(
        grounded_facts=facts,
        missing_info=missing_info or ["None noted for queried scope."],
        question=question,
        role=role,
        use_gemini=use_gemini,
    )

    return CopilotResponse(
        query=question,
        intent=intent,
        role_scope=role_scope,
        llm_provider="gemini" if gemini_used else "deterministic_rule_engine",
        gemini_used=gemini_used,
        gemini_fallback_reason=fallback_reason,
        verified_database_facts=facts,
        ai_interpretation=llm_interp or det_interp,
        missing_information=missing_info or ["No major evidence gaps identified for this query scope."],
        recommendations_requiring_human_approval=_role_recommendations(role, recs),
        supporting_records=records[:10],
        confidence_or_uncertainty=uncertainty,
        responsible_ai_notice=RESPONSIBLE_AI_NOTICE,
        generated_at=_utc_now(),
    )


def summarize_intervention_evidence(
    db: Session,
    current_user: User,
    intervention_id: int,
    use_gemini: bool = True,
) -> Optional[CopilotResponse]:
    interventions = _load_full_context(db)
    item = next((i for i in interventions if i.id == intervention_id), None)
    if not item:
        return None

    role = current_user.role
    role_scope = ROLE_SCOPE_MAP.get(role, ROLE_SCOPE_MAP["evaluator"])
    latest_v = item.ai_verifications[0] if item.ai_verifications else None
    latest_ins = item.inspections[0] if item.inspections else None
    open_alerts = [a for a in item.alerts if a.status != "resolved"]

    facts = [
        f"Intervention {item.code}: '{item.title}' ({item.intervention_type.replace('_', ' ')}) at {item.location.name if item.location else 'Unknown'}.",
        f"Before/After Imagery: before_attached={bool(item.before_image_url)}, after_attached={bool(item.after_image_url)}, total_evidence_files={len(item.evidence_files)}.",
        f"Verification Status: '{item.verification_status}' | Latest AI Model: {latest_v.model_name if latest_v else 'None'} (confidence {round(latest_v.confidence_score * 100) if latest_v else 0}%).",
        f"Latest Condition: '{latest_ins.condition if latest_ins else (latest_v.overall_condition if latest_v else 'unverified')}' from {len(item.inspections)} inspection(s).",
        f"Maintenance History: {len(item.alerts)} total alert(s), {len(open_alerts)} currently open/unresolved.",
    ]
    if latest_v and latest_v.uncertainty_flags:
        facts.append(f"AI Uncertainty Flags: {', '.join(latest_v.uncertainty_flags)}.")

    missing = _missing_info_for_item(item)
    if latest_v and latest_v.requires_human_review and not latest_v.reviewed_at:
        missing.append(f"{item.code}: Authorized human sign-off on AI verification is still pending.")

    det_interp = (
        f"Evidence summary for {item.code}: Photographic comparison has "
        f"{'both before and after frames' if item.before_image_url and item.after_image_url else 'incomplete before/after pairing'}. "
        f"Visual verification reads '{item.verification_status.replace('_', ' ')}' with {len(open_alerts)} open maintenance alert(s). "
        "Note: Object detection never certifies functional compliance or road safety."
    )

    recs = [
        CopilotRecommendation(
            action=latest_v.recommended_action if latest_v else "Upload clear daylight post-intervention image for AI + human review.",
            responsible_roles=["authority", "inspector"],
            rationale="Human review required to confirm field condition and close any open alerts.",
        )
    ]

    llm_interp, gemini_used, fallback_reason = _call_gemini_grounded(
        grounded_facts=facts,
        missing_info=missing or ["No critical missing fields noted."],
        question=f"Summarize before/after evidence, condition, uncertainty, and actions for {item.code}.",
        role=role,
        use_gemini=use_gemini,
    )

    return CopilotResponse(
        query=f"Evidence Summary: {item.code}",
        intent="evidence_summarization",
        role_scope=role_scope,
        llm_provider="gemini" if gemini_used else "deterministic_rule_engine",
        gemini_used=gemini_used,
        gemini_fallback_reason=fallback_reason,
        verified_database_facts=facts,
        ai_interpretation=llm_interp or det_interp,
        missing_information=missing or ["No critical photographic gaps; physical functional testing remains external."],
        recommendations_requiring_human_approval=_role_recommendations(role, recs),
        supporting_records=[_build_record_ref(item, f"Verif: {item.verification_status} | Inspections: {len(item.inspections)}")],
        confidence_or_uncertainty=(
            f"Verification confidence={round(latest_v.confidence_score * 100)}% (NOT detection accuracy); functional compliance unverified by imagery."
            if latest_v
            else "No AI verification run executed yet."
        ),
        responsible_ai_notice=RESPONSIBLE_AI_NOTICE,
        generated_at=_utc_now(),
    )


def build_copilot_decision_report(
    db: Session,
    current_user: User,
    intervention_id: int,
    use_gemini: bool = True,
) -> Optional[CopilotDecisionReport]:
    interventions = _load_full_context(db)
    item = next((i for i in interventions if i.id == intervention_id), None)
    if not item:
        return None

    summary_resp = summarize_intervention_evidence(db, current_user, intervention_id, use_gemini=use_gemini)
    assert summary_resp is not None
    latest_v = item.ai_verifications[0] if item.ai_verifications else None
    open_alerts = [a for a in item.alerts if a.status != "resolved"]

    return CopilotDecisionReport(
        generated_at=_utc_now(),
        role_scope=ROLE_SCOPE_MAP.get(current_user.role, ROLE_SCOPE_MAP["evaluator"]),
        is_demo_record=item.is_demo,
        llm_provider=summary_resp.llm_provider,
        gemini_used=summary_resp.gemini_used,
        road_location={
            "name": item.location.name if item.location else "Unknown",
            "road_category": item.location.road_category if item.location else "Unknown",
            "road_type": item.location.road_type if item.location else "Unknown",
            "highway_code": item.location.highway_code if item.location else None,
            "district": item.location.district if item.location else None,
            "state": item.location.state if item.location else None,
            "latitude": item.location.latitude if item.location else None,
            "longitude": item.location.longitude if item.location else None,
        },
        intervention_details={
            "id": item.id,
            "code": item.code,
            "title": item.title,
            "intervention_type": item.intervention_type,
            "severity": item.severity,
            "status": item.status,
            "identified_hazard": item.identified_hazard,
            "expected_outcome": item.expected_outcome,
            "authority": item.responsible_authority.name if item.responsible_authority else "Unassigned",
            "target_completion_date": str(item.target_completion_date) if item.target_completion_date else None,
        },
        implementation_verification_status={
            "verification_status": item.verification_status,
            "latest_model": f"{latest_v.model_name} v{latest_v.model_version}" if latest_v else "None",
            "confidence_score": latest_v.confidence_score if latest_v else None,
            "requires_human_review": latest_v.requires_human_review if latest_v else True,
            "human_override_status": latest_v.human_override_status if latest_v else None,
            "human_review_notes": latest_v.human_review_notes if latest_v else None,
            "uncertainty_flags": latest_v.uncertainty_flags if latest_v else [],
        },
        inspection_findings=[
            {
                "id": ins.id,
                "inspection_date": str(ins.inspection_date),
                "condition": ins.condition,
                "weather_condition": ins.weather_condition or "unavailable",
                "lighting_condition": ins.lighting_condition or "unavailable",
                "notes": ins.notes,
                "requires_maintenance": ins.requires_maintenance,
            }
            for ins in item.inspections
        ],
        maintenance_history=[
            {
                "id": a.id,
                "title": a.title,
                "severity": a.severity,
                "status": a.status,
                "age_days": _alert_age_days(a),
                "assigned_to": a.assigned_to.full_name if a.assigned_to else "Unassigned",
                "recommendation": a.recommendation,
            }
            for a in item.alerts
        ],
        outstanding_issues=[
            {
                "id": a.id,
                "severity": a.severity,
                "status": a.status,
                "title": a.title,
                "description": a.description,
            }
            for a in open_alerts
        ],
        evidence_references=[
            {
                "id": ev.id,
                "file_type": ev.file_type,
                "evidence_source": ev.evidence_source,
                "image_quality_status": ev.image_quality_status,
                "sha256_hash": ev.sha256_hash,
                "public_url": ev.public_url,
            }
            for ev in item.evidence_files
        ],
        missing_information=summary_resp.missing_information,
        suggested_next_actions=summary_resp.recommendations_requiring_human_approval,
        ai_interpretation=summary_resp.ai_interpretation,
        responsible_ai_notice=RESPONSIBLE_AI_NOTICE,
    )


def generate_copilot_decision_pdf(report: CopilotDecisionReport) -> bytes:
    """Render structured 9-section AI Copilot Decision Support summary as PDF."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"FIXTRACE Copilot Brief - {report.intervention_details['code']}",
    )
    styles = getSampleStyleSheet()
    title_s = ParagraphStyle("CopTitle", parent=styles["Heading1"], fontSize=15, textColor=colors.HexColor("#0F172A"), spaceAfter=4)
    h2_s = ParagraphStyle("CopH2", parent=styles["Heading2"], fontSize=10.5, textColor=colors.HexColor("#0D9488"), spaceBefore=8, spaceAfter=3)
    body_s = ParagraphStyle("CopBody", parent=styles["Normal"], fontSize=8.8, leading=12.5, textColor=colors.HexColor("#1E293B"))

    demo_tag = " [DEMO DATA RECORD]" if report.is_demo_record else ""
    story = [
        Paragraph(f"FIXTRACE AI COPILOT DECISION SUPPORT BRIEF{demo_tag}", title_s),
        Paragraph(
            f"Code: <b>{report.intervention_details['code']}</b> | Provider: {report.llm_provider} | Generated: {report.generated_at.isoformat()}",
            body_s,
        ),
        Paragraph("1. Road Location & 2. Intervention Details", h2_s),
        Paragraph(
            f"<b>Location:</b> {report.road_location['name']} ({report.road_location['road_category']} - {report.road_location['road_type']})<br/>"
            f"<b>Title:</b> {report.intervention_details['title']} | <b>Status:</b> {report.intervention_details['status']} | <b>Hazard:</b> {report.intervention_details['identified_hazard']}",
            body_s,
        ),
        Paragraph("3. Implementation Verification & AI Synthesis", h2_s),
        Paragraph(
            f"<b>Verification:</b> {report.implementation_verification_status['verification_status']} "
            f"(Model: {report.implementation_verification_status['latest_model']})<br/>"
            f"<b>AI Interpretation:</b> {report.ai_interpretation}",
            body_s,
        ),
        Paragraph("4. Inspection Findings", h2_s),
    ]

    if report.inspection_findings:
        rows = [["Date", "Condition", "Weather / Light", "Notes"]]
        for ins in report.inspection_findings[:6]:
            rows.append([ins["inspection_date"], ins["condition"], f"{ins['weather_condition']} / {ins['lighting_condition']}", (ins["notes"] or "-")[:70]])
        tbl = Table(rows, colWidths=[24 * mm, 24 * mm, 36 * mm, 96 * mm])
        tbl.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")), ("FONTSIZE", (0, 0), (-1, -1), 7.8), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]))
        story.append(tbl)
    else:
        story.append(Paragraph("No field inspections logged yet.", body_s))

    story.append(Paragraph("5. Maintenance History & 6. Outstanding Issues", h2_s))
    if report.maintenance_history:
        for m in report.maintenance_history[:5]:
            story.append(Paragraph(f"- [{m['severity'].upper()} / {m['status']}] {m['title']} (Assigned: {m['assigned_to']})", body_s))
    else:
        story.append(Paragraph("No maintenance alerts recorded.", body_s))

    story.append(Paragraph("7. Evidence References", h2_s))
    for ev in report.evidence_references[:5]:
        story.append(Paragraph(f"- EV-{ev['id']} ({ev['file_type']}, {ev['evidence_source']}, quality={ev['image_quality_status']}) SHA-256: {ev['sha256_hash'][:18]}...", body_s))
    if not report.evidence_references:
        story.append(Paragraph("No evidence files uploaded.", body_s))

    story.append(Paragraph("8. Missing Information", h2_s))
    for miss in report.missing_information:
        story.append(Paragraph(f"- {miss}", body_s))

    story.append(Paragraph("9. Suggested Next Actions (Human Approval Required)", h2_s))
    for act in report.suggested_next_actions:
        story.append(Paragraph(f"- {act.action} (Roles: {', '.join(act.responsible_roles)})", body_s))

    story.append(Spacer(1, 5))
    story.append(Paragraph(f"<b>Responsible AI Notice:</b> {report.responsible_ai_notice}", body_s))

    doc.build(story)
    return buf.getvalue()
