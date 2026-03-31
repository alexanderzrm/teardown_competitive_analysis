# Competitive Benchmark One-Pager

*Generated: March 30, 2026 23:08*

---

## Scope

| Metric | Value |
|---|---|
| Devices analyzed | 10,101 |
| Teardown manuals | 3,682 |
| Brands covered | 116 |
| Median device price | $140 |
| Avg TCI Score | 39.0 / 100 |

---

## Top 5 Most Complex Teardowns

| Manual | TCI | Steps | Unique Tools |
|---|---|---|---|
| iPhone 7 Logic Board Replacement | 67.4 | 39 | 12 |
| iPhone 7 Plus Logic Board Replacement | 67.2 | 40 | 12 |
| iPhone 7 Power Button Replacement | 66.9 | 60 | 13 |
| iPhone 7 Power and Volume Control Cable Replacement | 66.9 | 66 | 14 |
| iPhone 7 Volume Control Buttons Replacement | 66.8 | 68 | 14 |

---

## Top TCI Differentials

| Higher Complexity | Lower Complexity | Δ TCI (pts) |
|---|---|---|
| iPhone SE | LG Android Phone | 42.8 |
| iPhone SE | Motorola V950 Renegade | 42.8 |
| iPhone SE | Samsung Android Phone | 42.2 |
| iPhone SE | Microsoft Lumia 532 Dual SIM | 41.2 |
| iPhone 6s Plus | LG Android Phone | 39.5 |

---

## Key Insights

- **High TCI devices (>60)** require dedicated service workflows and specialist toolkits.
- **TCI sub-scores**: procedure complexity (50 %), tooling complexity (35 %), evidence richness (15 %).
- **Evidence richness** (image-per-step ratio) proxies documentation quality for field technicians.
- iFixit data is licensed **CC BY-NC-SA 4.0** — attribution required, non-commercial use only.

---

## PLM Database Schema Mapping

| Export Sheet | PLM / ERP Concept |
|---|---|
| `device_table` | Product master / BOM header |
| `procedure_steps` | Service BOM / Work Instructions (WI) |
| `toolbox` | Tool catalogue (MRO / Tooling master) |
| `derived_metrics` | Quality KPIs / Complexity attributes on BOM |

---

## Export Files

- `competitive_benchmark_*.xlsx` — Four-sheet Excel workbook (device, steps, toolbox, metrics)
- `competitive_benchmark_*.pptx` — Six-slide PowerPoint deck
- `competitive_one_pager_*.md` — This document

---

*Data sources: iFixit repair guides (CC BY-NC-SA 4.0) · GSMArena community database (private research use only)*
