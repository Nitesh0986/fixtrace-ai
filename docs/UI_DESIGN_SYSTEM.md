# FIXTRACE — UI Design System

## 1. Visual Direction & Palette

FIXTRACE implements a **Mission Control for Road Safety Infrastructure** design system tailored for highway engineers, field inspectors, and transport authorities:

| Token Role | Hex | Usage |
|---|---|---|
| Primary Canvas | `#070C17` | Application shell background (`command-grid-bg` subtle radial atmospheric glow) |
| Elevated Chrome | `#0D1524` / `#0B1220` | Top command header, collapsible navigation rail, inner wells |
| Card / Panel Surface | `#111A2B` / `#151F30` | Crisp bordered operational panels (`border-slate-800/90`) |
| Primary Accent | `#35D6C5` | Electric teal primary CTAs, active nav states, verification accents |
| Secondary Accent | `#4D8DFF` | Informational accents, demo badges, inspector cues |
| Success | `#35C98A` | Verified visual detections, measured telemetry |
| Warning | `#F5B942` | Pending verification, human-review flags, uncertainty banners |
| Critical | `#FF5C68` | Damaged/missing infrastructure, overdue or critical alerts |
| Text Primary | `#F4F7FC` | High-contrast headings and metrics |
| Text Secondary | `#94A3B8` | Labels, metadata, provenance subtitles |

---

## 2. Typography

Configured in `frontend/index.html` and `frontend/src/index.css`:
- **Display & Headings:** `Plus Jakarta Sans`, `Space Grotesk` (`-0.02em` tracking)
- **Body & UI Controls:** `Inter` (`-0.01em` tracking)
- **Codes, GPS & Hashes:** `JetBrains Mono`
- **Metrics:** `.tabular-nums` (`font-variant-numeric: tabular-nums`) applied across all KPI tiles and analytics tables.

---

## 3. Core Component Primitives (`frontend/src/components/ui/`)

1. **`Button.tsx`:** Unified variants (`primary`, `secondary`, `destructive`, `ghost`, `icon`), sizes (`sm`, `md`, `lg`), animated `Loader2` spinner when `loading=true`, subtle press scale feedback (`active:scale-[0.98]`), and high-contrast `focus-visible` teal rings.
2. **`Card.tsx`:** `Panel` container and clickable `KpiCard` supporting drilldown `Link` targets and tabular numeric readouts.
3. **`EmptyState.tsx`:** Actionable empty-database / zero-result component directing operators to register locations, interventions, inspections, or speed observations.
4. **`ConfirmDialog.tsx`:** Accessible `role="dialog"` modal guarding destructive actions (intervention deletions, demo data clearing/resets).
