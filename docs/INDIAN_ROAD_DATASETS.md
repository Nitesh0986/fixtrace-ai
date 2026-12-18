# FIXTRACE — Indian Road Infrastructure Datasets & Target Class Taxonomy

**Document Purpose:** Evidence-based survey of publicly available road datasets, gap analysis against Indian rural/highway safety interventions, and the canonical 8-class FIXTRACE annotation taxonomy.

---

## PART 1: PUBLIC DATASET RESEARCH & DOMAIN GAP ANALYSIS

> **Scientific Integrity Notice:** All dataset counts, annotation formats, and license constraints below reflect verified published specifications. Where an automated download is restricted by portal registration or non-commercial licensing, manual acquisition steps are specified in `ai/dataset/README.md`.

### 1. India Driving Dataset (IDD)
- **Official Source:** IIIT Hyderabad — INSAAN Portal (`https://idd.insaan.iiit.ac.in/`)
- **Geographic Relevance:** High — captured on Indian urban, semi-urban, and highway corridors (Hyderabad, Bangalore, and surrounding road environments).
- **Available Object Categories:** 34–40 main classes across a 4-level label hierarchy (depending on IDD Segmentation vs. IDD Detection release), including Indian-specific unstructured road entities such as `auto-rickshaw`, `animal`, `drivable muddy shoulder`, `curb/median`, `billboard`, `traffic sign`, `traffic light`, and `pole`.
- **Image Count & Annotation Format:** IDD 20K (Segmentation) contains ~20,000 finely annotated polygon images; IDD Detection contains 40,000–47,000+ bounding-box annotated images; extended multimodal/3D subsets exceed 95,000 frames. Annotations are provided in JSON/XML (Cityscapes/Pascal VOC style).
- **Licensing & Usage Restrictions:** Academic and research use under IIIT Hyderabad End-User License Agreement; requires account registration and terms acceptance on the official IDD portal prior to download. Commercial deployment requires separate permission.
- **FIXTRACE Infrastructure Support:** Partial — supports generic `traffic sign`, `pole`, and road context, but lacks fine-grained Indian IRC-67 speed-limit vs. chevron boards, rumble strips, crash barriers, and pedestrian crossing condition labels.
- **Limitations & Domain Mismatch:** Heavy focus on moving traffic actors and drivable-area segmentation rather than fixed roadside safety countermeasures and post-installation asset deterioration.

### 2. Mapillary Traffic Sign Dataset (MTSD)
- **Official Source:** Mapillary Research (`https://www.mapillary.com/dataset/trafficsign`)
- **Geographic Relevance:** Global street-level imagery (predominantly North America, Europe, and global urban contributors; partial Indian coverage).
- **Available Object Categories:** 300+ fine-grained traffic sign classes (regulatory speed limits, triangular warning signs, chevrons, pedestrian crossing signs, no-entry, etc.).
- **Image Count & Annotation Format:** 100,000 high-resolution street-level images (52,000 fully annotated + 48,000 partially annotated) containing 320,000+ annotated sign bounding boxes in JSON format.
- **Licensing & Usage Restrictions:** Creative Commons Attribution-NonCommercial-ShareAlike (`CC BY-NC-SA`) plus Mapillary Research Use License. Requires Mapillary/Meta account login. Non-commercial restriction limits direct proprietary commercial redistribution without licensing.
- **FIXTRACE Infrastructure Support:** Strong for **speed-limit signs**, **warning signs**, and **chevron boards** (shape/category priors), zero coverage for rumble strips, road markings, crash barriers, or streetlights.
- **Limitations & Domain Mismatch:** European/US sign typography, mounting poles, and clean lane backgrounds differ from weathered Indian rural shoulders, hand-painted signage, and regional language supplementary plates.

### 3. Kaggle Indian Traffic Sign Datasets (Public Community Collections)
- **3A. Indian Traffic Sign Dataset (59 Classes):**
  - **Source:** Kaggle (public community dataset)
  - **Geographic Relevance:** High — Indian IRC-67 signage types.
  - **Categories & Format:** 59 cropped traffic-sign classification classes (~13,971 images, standardized crops with CSV class labels).
  - **License:** `CC0: Public Domain`.
  - **Limitations:** Image-level **classification crops only** (no full-scene bounding boxes), making it unsuitable alone for full road-scene object detection, though useful as a second-stage sign-legend classifier.
- **3B. Traffic Signs Dataset (Indian Roads — YOLO Format):**
  - **Source:** Kaggle (public community dataset)
  - **Geographic Relevance:** High — Indian daytime, foggy, and night road scenes.
  - **Categories & Format:** 5 macro-classes (`Regulatory`, `Mandatory`, `Informatory`, `General`, `Warning`) in YOLO bounding-box `.txt` format.
  - **License:** `MIT License`.
  - **Limitations:** Macro-level taxonomy collapses speed-limit signs and other regulatory signs into a single `Regulatory` bucket and does not include chevrons, crash barriers, rumble strips, or pavement markings.

### 4. BDD100K (Berkeley DeepDrive 100K)
- **Official Source:** UC Berkeley DeepDrive (`https://bdd-data.berkeley.edu/` / `https://github.com/bdd100k/bdd100k`)
- **Geographic Relevance:** Low-to-Moderate — primarily US urban/highway dashcam footage (New York, San Francisco Bay Area).
- **Available Object Categories:** 10 object detection classes (including `traffic sign` and `traffic light`), plus lane marking annotations (solid/dashed, white/yellow, crosswalks) and semantic/instance segmentation (`pole`, `street light` in segmentation).
- **Image Count & Annotation Format:** 100,000 keyframe images (1280×720; 70,000 train / 10,000 val / 20,000 test) with JSON labels.
- **Licensing & Usage Restrictions:** BDD100K License (free for non-commercial research; check UC Berkeley license terms for commercial use).
- **FIXTRACE Infrastructure Support:** Useful pretraining source for **road markings**, **pedestrian crossings**, and **streetlights**; zero coverage for Indian chevron boards or rumble strips.
- **Limitations & Domain Mismatch:** Left-hand vs. right-hand driving side, US yellow-diamond warning signs vs. Indian IRC-67 red-triangle warning signs, and clean US interstate geometry vs. Indian rural roads.

### 5. RDD2022 — India Country Subset (Road Damage Dataset 2022)
- **Official Source:** CRDDC'2022 / Crowdsensing Road Damage Dataset (`https://github.com/sekilab/RoadDamageDetector`)
- **Geographic Relevance:** High — India subset captured across Delhi, Gurugram, and non-metropolitan Haryana.
- **Available Object Categories:** 4 pavement surface damage classes (`D00` Longitudinal Crack, `D10` Transverse Crack, `D20` Alligator Crack, `D40` Pothole).
- **Image Count & Annotation Format:** 7,706 images in India subset (5,394 train / 1,156 val / 1,156 test) at 720×720 resolution in Pascal VOC XML format.
- **Licensing & Usage Restrictions:** Open academic dataset (CC BY 4.0 / Challenge terms; verify exact repository LICENSE file prior to redistribution).
- **FIXTRACE Infrastructure Support:** Complementary context for pavement surface deterioration near rumble strips or pedestrian crossings, but **does not annotate road-safety countermeasures**.

### Dataset Coverage Matrix Across FIXTRACE's 8 Target Classes

| FIXTRACE Target Class | IDD | MTSD | Kaggle Indian (YOLO 5-cls) | BDD100K | Custom Indian Audit Dataset Needed? |
| --- | --- | --- | --- | --- | --- |
| `0: speed_limit_sign` | Generic sign | Yes (Global) | Merged in Regulatory | Generic sign | **Yes** (IRC-67 circular km/h signs) |
| `1: warning_sign` | Generic sign | Yes (Global) | Yes (Macro) | Generic sign | **Yes** (IRC-67 red-border triangles) |
| `2: chevron_sign` | No | Partial | No | No | **Yes** (Critical gap on rural curves) |
| `3: crash_barrier` | No | No | No | No | **Yes** (IRC-119 W-beam / concrete) |
| `4: rumble_strips` | No | No | No | No | **Yes** (IRC-99 transverse bars) |
| `5: road_markings` | Drivable area | No | No | Yes (US lanes) | **Yes** (IRC-35 edge/centerlines) |
| `6: pedestrian_crossing` | No | Sign only | No | Crosswalk lane attr | **Yes** (IRC-35 zebra bars) |
| `7: streetlight` | Pole only | No | No | Segmentation only | **Yes** (Pole + luminaire head state) |

---

## PART 2: FIXTRACE 8-CLASS TARGET TAXONOMY

Every image in the FIXTRACE training/evaluation pipeline uses the canonical 8-class YOLO index mapping (`0`–`7`):

### Class `0`: `speed_limit_sign` (IRC-67 Regulatory Speed-Limit Sign)
- **Visual Characteristics:** White circular plate with thick crimson/red circular border and black numeric legend (e.g., `20`, `30`, `40`, `50`, `60`, `80`, `100`) mounted on tubular/angle post.
- **Damaged / Deteriorated Conditions:** Faded red border (UV chalking), bent/twisted post, bullet/stone dents, peeled retroreflective sheeting, rust streaks, missing legend digits.
- **Occlusion & Lighting Challenges:** Roadside tree canopy, truck/bus occlusion, night headlight glare/washout, monsoon mud splatter.
- **Visually Detectable:** Presence of sign plate, approximate orientation, gross physical bending/rust, severe foliage occlusion.
- **Requires Human / Sensor Inspection:** Exact IRC-67 placement distance upstream of hazard, night retroreflectivity coefficient ($R_A$ retroreflectometer), foundation concrete stability, legal speed-zone consistency.

### Class `1`: `warning_sign` (IRC-67 Cautionary Warning Sign)
- **Visual Characteristics:** Equilateral triangle (apex upward) with red border, white background, and black pictogram (school ahead, pedestrian, curve, narrow bridge, hump) — occasionally yellow fluorescent backing in school zones.
- **Damaged / Deteriorated Conditions:** Bent corners, obscured pictogram, delaminated sheeting, tilted mounting post.
- **Occlusion & Lighting Challenges:** Overgrown village/monsoon vegetation, commercial shop hoardings/banners tied to sign posts, backlighting at dawn/dusk.
- **Visually Detectable:** Triangular border/plate presence, foliage overlap, gross structural tilt.
- **Requires Human / Sensor Inspection:** Sight-distance clearance (≥ stopping sight distance), sign height above carriageway, retroreflective compliance.

### Class `2`: `chevron_sign` (IRC-67 Curve Alignment Chevron Board)
- **Visual Characteristics:** Rectangular board with yellow/white background and bold black chevron arrow(s) (`>>>` or single arrow) mounted sequentially on outer curve shoulders.
- **Damaged / Deteriorated Conditions:** Knocked-down post from run-off-road grazing, missing panel in sequence, mud/dust coating reducing contrast.
- **Occlusion & Lighting Challenges:** High-grass embankments, night-time dark gaps when retroreflective sheeting fails.
- **Visually Detectable:** Yellow-black rectangular chevron panels, missing gaps in visible sequence, severe tilt/impact bend.
- **Requires Human / Sensor Inspection:** Curve radius advisory consistency, lateral clearance from carriageway edge, night retroreflectivity.

### Class `3`: `crash_barrier` (IRC-119 W-Beam / Concrete Roadside Barrier)
- **Visual Characteristics:** Continuous galvanized metallic W-beam rail (or New Jersey concrete barrier) on steel I/C posts along embankments, bridges, and curves, often with yellow/red delineator reflectors.
- **Damaged / Deteriorated Conditions:** Impact-dented or buckled rail beam, sheared posts, rusted/missing splice bolts, unanchored blunt end-terminal.
- **Occlusion & Lighting Challenges:** Tall roadside grass, parked vehicles along shoulders, shadows under bridges.
- **Visually Detectable:** Continuous rail alignment, gross impact buckling/sagging, missing rail sections.
- **Requires Human / Sensor Inspection:** Post embedment depth, bolt torque, dynamic deflection clearance behind barrier, crashworthy end-terminal certification.

### Class `4`: `rumble_strips` (IRC-99 Transverse Speed-Calming Strips)
- **Visual Characteristics:** Series of 4–8 parallel transverse raised yellow or white thermoplastic bars spanning the carriageway approach to junctions, schools, or toll/village entries.
- **Damaged / Deteriorated Conditions:** Abraded paint/thermoplastic in wheel paths, broken asphalt strips, partial resurfacing cover-up.
- **Occlusion & Lighting Challenges:** Dust/sand accumulation on rural roads, wet asphalt specular reflection, vehicle shadows.
- **Visually Detectable:** Periodic transverse yellow/white striping across lane width, severe wheel-track abrasion gaps.
- **Requires Human / Sensor Inspection:** Raised strip height/profile thickness (mm), acoustic/tactile vibration effectiveness, drainage pooling check.

### Class `5`: `road_markings` (IRC-35 Edge, Center & Stop Lines)
- **Visual Characteristics:** Longitudinal continuous white shoulder edge lines, dashed/solid centerlines, or double-yellow no-overtaking lines with glass-bead texture.
- **Damaged / Deteriorated Conditions:** Faded/chipped paint (< 30% contrast), covered by mud/gravel, obliterated by road patching.
- **Occlusion & Lighting Challenges:** Heavy traffic congestion covering road surface, wet-night glare, strong oblique tree shadows.
- **Visually Detectable:** Line continuity, lateral edge delineation presence, gross fading vs. asphalt background.
- **Requires Human / Sensor Inspection:** Retroreflectometer ($mcd/m^2/lx$) night wet performance, skid resistance, exact lane-width geometry.

### Class `6`: `pedestrian_crossing` (IRC-35 Zebra Crossing)
- **Visual Characteristics:** Series of broad parallel white longitudinal bars perpendicular to pedestrian travel path, usually paired with stop line and refuge/curb ramps.
- **Damaged / Deteriorated Conditions:** Worn center bars in wheel paths, pothole breaks inside crossing zone, encroached by parked vehicles/vendors.
- **Occlusion & Lighting Challenges:** Crowds/vehicles standing over stripes during peak hours, foreshortened perspective from low-angle roadside cameras.
- **Visually Detectable:** Periodic white zebra stripe cluster, visible fade/erosion, physical obstruction by vehicles/debris.
- **Requires Human / Sensor Inspection:** Tactile paving at curb ramps, signal timing / pedestrian phase safety, night illumination lux level at crosswalk.

### Class `7`: `streetlight` (Highway & Junction Luminaire)
- **Visual Characteristics:** Vertical steel/concrete pole with single or twin bracket arm and LED/sodium luminaire housing above carriageway/junction.
- **Damaged / Deteriorated Conditions:** Leaning/impact-damaged pole, missing luminaire head, unlit/dark lamp during night inspection, exposed wiring cover.
- **Occlusion & Lighting Challenges:** Daytime images cannot verify electrical operation; night images suffer from lens flare or underexposed pole structures.
- **Visually Detectable:** Pole presence, luminaire fixture attachment, visible illumination halo in night photographs.
- **Requires Human / Sensor Inspection:** Ground illuminance (lux uniformity grid), earthing & electrical safety, timer/photocell reliability, structural base bolts.

---

> **Compliance Guardrail:** Under NO circumstances does visual detection in FIXTRACE certify IRC-67, IRC-35, IRC-99, or IRC-119 engineering compliance. Automated detection serves exclusively as auditable visual evidence supporting human road-safety authority review.
