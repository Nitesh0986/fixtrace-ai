# FIXTRACE — Speed & Safety Impact Measurement Framework

**Core Theme:** Safer Speeds on Rural Roads and Highways  
**Governing Principle:** Observing a difference between a "before" speed measurement and an "after" speed measurement does **not** prove causal impact of a road intervention.

---

## 1. Core Speed & Exposure Metrics Tracked

Stored in `effectiveness_measurements` (`backend/app/models/effectiveness.py`) and served via `/api/analytics/effectiveness`:

| Metric | Field Name | Engineering Purpose |
|---|---|---|
| Mean Vehicle Speed (km/h) | `avg_speed_kmh` | Captures overall corridor speed shift across all sampled vehicles. |
| Median Speed (km/h) | `median_speed_kmh` | Robust against extreme outlier speeding vehicles. |
| 85th Percentile Speed ($V_{85}$) | `p85_speed_kmh` | Standard traffic engineering benchmark for operating speed and signage/geometric design alignment. |
| Speeding Percentage | `violation_rate_pct` | Share of sampled vehicles exceeding the posted `speed_limit_kmh`. |
| Vehicle Count / Sample Size | `vehicle_count`, `sample_size` | Minimum sample statistical power check (target $n \ge 300$ free-flow vehicles per period across off-peak and peak windows). |
| Binned Speed Distribution | `speed_distribution` | Share of traffic across speed bins (`under_limit_pct`, `limit_to_plus10_pct`, `plus10_to_plus20_pct`, `over_plus20_pct`) to inspect tail compression rather than averages alone. |

Unavailable metrics must remain `null` / `"unavailable"` and are never interpolated or backfilled with synthetic values.

---

## 2. Mandatory Confounding Factors Recorded

Every measurement period captures explicit confounder metadata:

1. **Time of Day (`time_of_day_window`):** Peak commuter windows vs free-flow midday/night periods exhibit substantially different baseline speeds.
2. **Traffic Volume (`traffic_volume_vph`):** Congestion slows vehicles independently of road signage; free-flow headways ($\ge 4$ seconds) must be isolated where possible.
3. **Vehicle Composition (`heavy_vehicle_pct`):** Trucks, buses, tractors, and two-wheelers have divergent operating speeds on Indian highways.
4. **Weather & Surface (`weather_condition`):** Monsoon rain or fog suppresses speeds regardless of countermeasures.
5. **Road Geometry (`road_geometry_notes`):** Grade, shoulder width, curve radius, and roadside friction constrain speed choice.
6. **Enforcement Activity (`enforcement_present`):** Temporary police speed traps or interceptor vans cause transient speed drops that cannot be attributed to passive signage.
7. **Seasonal & Calendar Effects (`season_label`):** Harvest transport, school terms, or festival surges alter both volume and speed variance.

---

## 3. Recommended Quasi-Experimental Evaluation Designs

FIXTRACE tracks `study_design` on every effectiveness observation and supports three progressive rigor tiers:

### Tier 1 — Simple Before-After (`simple_before_after`)
- Compares treatment corridor before vs after within equivalent day-of-week, weather, and hour windows.
- **Limitation:** Vulnerable to secular time trends, seasonal drift, and regression-to-mean bias. Reported strictly as descriptive telemetry.

### Tier 2 — Before-After with Matched Control Site / Difference-in-Differences (`before_after_with_control`)
- Pairs each treated highway/rural segment with a comparable untreated control corridor (`control_site_name`, `control_avg_speed_kmh`, `control_p85_speed_kmh`) monitored during the same calendar weeks.
- FIXTRACE computes net Difference-in-Differences change:
  $$\Delta_{\text{DiD}} = (\bar{V}_{\text{treat, after}} - \bar{V}_{\text{treat, before}}) - (\bar{V}_{\text{control, after}} - \bar{V}_{\text{control, before}})$$
- Helps isolate background traffic/seasonal shifts from local corridor speed changes.

### Tier 3 — Empirical Bayes (EB) Before-After Crash Evaluation (`empirical_bayes_planned`)
- For multi-year crash evaluation (beyond short-term 16-week pilots), simple crash counts before vs after suffer from **Regression-to-Mean (RTM)** bias because authorities naturally prioritize corridors that experienced an anomalous crash spike.
- Full crash impact attribution requires estimating expected long-term crash frequency via a **Safety Performance Function (SPF)** calibrated on reference corridors, weighted with observed prior crashes ($N_{\text{expected}}$), and comparing observed post-intervention crashes against EB-predicted counterfactual crashes over 1–3 years.
- FIXTRACE explicitly **prohibits generating crash-reduction percentages** without multi-year EB-ready records.

---

## 4. Speed Data Collection Hardware Compatibility

FIXTRACE accepts summarized survey outputs (`POST /api/analytics/effectiveness`) from:
- Handheld Doppler / LIDAR spot speed guns (cosine-angle corrected, free-flow sampling)
- Portable pneumatic road tubes or magnetic traffic counters
- Temporary pole-mounted radar speed classifiers (no personally identifiable video/plate retention required)

All uploaded records carry explicit provenance: `measured`, `estimated`, `demo`, or `unavailable`.
