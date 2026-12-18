# FIXTRACE — Real-World Indian Road Validation Plan

**Objective:** Establish a scientifically defensible validation protocol before relying on automated AI inference for Indian National Highways, State Highways, and rural PMGSY roads.

---

## 1. Why Current Benchmark Metrics Are Insufficient for Deployment

The current pipeline (`OpenCV-Road-Heuristic-Inspector v1.1.0`) is evaluated on a 64-case controlled synthetic/augmented suite (`ai/evaluation.py`). Real Indian road environments exhibit domain shifts not captured by synthetic imagery:
- Variable solar angle, monsoon glare, fog, and unlit rural night conditions.
- Heterogeneous background clutter (shopfront hoardings, banners tied to sign poles, parked trucks, foliage encroachment).
- Hand-painted or non-standard regional speed signs alongside official IRC-67 retroreflective plates.

Therefore, **no real-world detection accuracy is claimed yet**.

---

## 2. Stratified Field Validation Protocol

### Step A — Field Sampling Across 4 Indian Road Strata
Collect **minimum 1,000+ paired before/after/follow-up photographs** (with GPS + road category tags, stripped of EXIF & PII) stratified across:
1. **National Highways (NHAI):** 4-lane/6-lane corridors (high-speed signage, W-beam crash barriers, overhead lighting).
2. **State Highways (SH):** 2-lane undivided corridors (chevron curve boards, junction rumble strips).
3. **Rural Roads (PMGSY/MDR/ODR):** School zones, village approaches, unmarked shoulders, vegetation occlusion.
4. **Urban/Peri-Urban Arterials:** Pedestrian zebra crossings, mixed-traffic occlusion.

### Step B — Geographic & Corridor Split Isolation (Zero Data Leakage)
- Split `train / val / test` **by road corridor / district** (e.g., Chengalpattu corridors in train, Vellore & Trichy corridors held out strictly in test), **not** random frame-by-frame shuffling.
- Run `ai/dataset/prepare_dataset.py` (perceptual dHash deduplication) and `ai/dataset/analyze_dataset.py` to verify `cross_split_leakage_count == 0`.

### Step C — Independent Dual-Annotator Ground Truth
- Two trained road-safety engineers annotate bounding boxes across the 8 FIXTRACE classes (`0..7`) plus asset condition (`good`, `deteriorated`, `damaged`, `obstructed`).
- Resolve disagreements via senior highway safety auditor adjudication; track inter-annotator agreement (Cohen's $\kappa$ / IoU overlap).

### Step D — Acceptance Criteria Before Reducing Human Review
An updated model (`fixtrace_india_roads.pt`) may only transition from `validated_on_real_indian_roads: false` to `true` when held-out real Indian field test results achieve:
- Per-class **Recall $\ge 0.85$** and **Precision $\ge 0.85$** on primary signage/crossings.
- **False Negative Rate $\le 0.10$** on damaged/missing safety-critical alerts.
- Audited calibration confirming confidence scores are not overconfident under low-light or occlusion.
- **Human Sign-Off Remains Mandatory** for IRC engineering compliance, retroreflectivity, and structural integrity.
