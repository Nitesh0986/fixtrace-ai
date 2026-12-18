# FIXTRACE — Responsible AI Policy & Technical Safeguards

FIXTRACE is engineered as a **decision-support and accountability system**, never as an autonomous safety certification engine.

---

## Core Guardrails Enforced in Code & UI

1. **No Autonomous Safety Certification:**
   - Computer vision predictions (`VERIFIED VISUALLY`, `PARTIALLY VERIFIED`, `NOT DETECTED`, `DAMAGED`, `REQUIRES HUMAN INSPECTION`) never mark an intervention legally compliant or certify road safety without human authority sign-off.
2. **Confidence Is Not Real-World Accuracy:**
   - Heuristic match scores and detector confidences are displayed alongside explicit warnings clarifying whether the active engine (`OpenCV-Road-Heuristic-Inspector` or pretrained COCO YOLO) is **unvalidated on real Indian highways**.
3. **Automatic Uncertainty & Quality Escalation:**
   - Dark/night-time imagery, severe motion blur, heavy occlusion, unsupported asset classes (e.g., chevron boards or rumble strips under general COCO weights), and unstable ORB alignments automatically flag `HUMAN REVIEW REQUIRED`.
4. **EXIF Privacy & Tamper Transparency:**
   - EXIF metadata (timestamps, GPS) is stripped from stored evidence images on upload (`image_processing.py`) while any parsed capture GPS is labelled as **self-reported client metadata — NOT tamper-proof**.
5. **No Fabricated Causality or Accident Reductions:**
   - Stage 5 speed analytics and Stage 6 PDF dossiers distinguish `MEASURED`, `DEMO DATA`, `ESTIMATED`, and `UNAVAILABLE` provenance tags and state that raw before/after differences do not prove causal crash reduction without control corridors and Empirical Bayes evaluation.
6. **Database-Grounded Copilot Guardrails:**
   - The AI Decision Support Copilot answers strictly from retrieved SQL records, cleanly separates verified database facts from AI interpretation and missing fields, gracefully falls back to deterministic rules if Gemini is offline, and blocks unauthorized cross-role data access.

See also [docs/RESPONSIBLE_AI_COPILOT.md](RESPONSIBLE_AI_COPILOT.md) and [docs/DATA_GOVERNANCE.md](DATA_GOVERNANCE.md).
