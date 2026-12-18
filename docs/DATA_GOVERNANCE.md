# FIXTRACE — Pilot Data Governance, Provenance & Privacy Policy

---

## 1. Evidence Provenance & Chain of Custody

Every uploaded photograph (`evidence_files` table) records:
- `evidence_source`: Origin channel (`field_camera`, `mobile_app`, `dashcam`, `drone_uav`, `synthetic_demo`, `other`).
- `captured_at`: Capture timestamp supplied by EXIF `DateTimeOriginal` (when present) or explicit inspector input.
- `sha256_hash`: Cryptographic SHA-256 digest of the sanitized stored image to detect post-upload tampering.
- `uploaded_by_id` & `created_at`: Authenticated user identity and server UTC ingestion timestamp.
- `image_quality_status`: Automated OpenCV blur (Laplacian variance) and exposure check (`adequate`, `low_light`, `blurry`, `overexposed`).
- Immutable retention: Follow-up inspections link to new `evidence_files` records rather than overwriting historical photographs.

---

## 2. EXIF Stripping & GPS Trust Policy

1. **Privacy First (EXIF Removal):** Every JPEG/PNG uploaded to `/api/evidence/upload` is decoded through Pillow, validated, and re-encoded **without EXIF headers** before saving to local disk or Cloudinary (`privacy_note`: *"EXIF metadata stripped; no facial recognition or ANPR performed."*).
2. **Untrusted Device GPS Notice:** Before EXIF headers are purged from the stored artifact, numeric EXIF GPS coordinates (if present) may be extracted into `exif_gps_latitude` / `exif_gps_longitude` alongside optional self-reported `reported_latitude` / `reported_longitude`.
3. **No Authenticity Claim:** Consumer camera and mobile EXIF tags can be trivially spoofed or drifted by multipath canyon error. FIXTRACE explicitly displays `gps_trust_note` (*"EXIF/device GPS is self-reported and NOT verified as tamper-proof"*) across API responses, UI verification cards, and PDF reports.

---

## 3. Responsible Epistemic Boundaries

FIXTRACE enforces four strictly separated verification layers in UI, API payloads (`/api/verification/*`), and PDF exports:

| Layer | What FIXTRACE Records | What It Explicitly Refuses to Claim |
|---|---|---|
| **1. Implementation Verification** | Visual presence of target signage/barriers/markings + human reviewer sign-off. | Does not guarantee construction spec or material grade. |
| **2. Condition Estimation** | Visual contrast, occlusion, fade, or structural tilt cues. | Not a structural engineering load test. |
| **3. Functional Verification** | Explicitly marked `not_established_by_imagery`. | Retroreflectivity (cd/lx/m^2), night lux intensity, or skid resistance cannot be measured from standard RGB photos. |
| **4. Safety Effectiveness** | Explicitly marked `requires_controlled_speed_or_crash_study`. | Detecting a speed sign never certifies lower vehicle speeds or fewer crashes. |

---

## 4. Telemetry Provenance Separation

All effectiveness rows carry an explicit enum `data_source_type`:
- `measured`: Actual calibrated field radar, LIDAR, or pneumatic tube counts with sample size and confounder metadata.
- `estimated`: Engineering estimate (must disclose estimation basis).
- `demo`: Synthetic fixtures (`is_demo = true`) for training and software verification.
- `unavailable`: Null numerical fields where data has not been collected; never backfilled or fabricated.

---

## 5. Role-Based Access Control (RBAC) & Audit Trail

- `admin`, `authority`, `inspector`, `maintenance`, and `evaluator` permissions are enforced via FastAPI JWT dependencies (`require_roles`).
- `evaluator` accounts are strictly read-only across all write endpoints (`/api/interventions`, `/api/evidence/upload`, `/api/inspections`, `/api/verification/*`, `/api/analytics/effectiveness`).
- All state-changing actions (`evidence_uploaded`, `ai_verification_executed`, `human_verification_review`, `inspection_created`, `effectiveness_recorded`, alert transitions) write immutable entries to `activity_logs`.
