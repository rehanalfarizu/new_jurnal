# Data preparation: from the source workbook to the analyzed files

This document lists every step between the Azure export workbook and the files the pipeline analyzes, with the rule, the reason and the number of records affected. It answers editor point 3. All counts come from the audit files written by the scripts:

- [`workbook_conversion_audit.json`](../results/full_recording/metrics/workbook_conversion_audit.json)
- [`camera_mask_audit.json`](../results/full_recording/metrics/camera_mask_audit.json)

```text
Azure export workbook (.xlsx, 92,160 rows)
  │  Step 1  scripts/xlsx_to_csv.py          verbatim cell text, nothing changed
  ▼
sensor_data_workbook.csv  ──────────────────────────────► full-recording analysis
  │  Step 2  scripts/mask_camera_inactive.py  occupancy → missing while camera off
  ├─► sensor_data_workbook_masked.csv  (for inspection)
  └─► sensor_data_camera_window.csv  ───────────────────► camera-active-period analysis
  │  Step 3  src/ pipeline (stages 2–6)      validation, one-minute grid, models, rules
  ▼
results/full_recording/   results/camera_active_period/
```

## Step 1 — Workbook to CSV

| | |
| --- | --- |
| Script | [`scripts/xlsx_to_csv.py`](../scripts/xlsx_to_csv.py) (standard library only) |
| Rule | Copy the text of every cell as it is. Empty or absent cells stay empty. No sorting, filtering, filling, rounding, unit conversion or timestamp change. |
| Reason | The pipeline reads CSV. |
| Records affected | 0 values changed. 92,160 data rows in, 92,160 out. |
| Input SHA-256 | `dd8b5028eda7bca0265da4ada881e1ed1f1ec84afb6b6f0a33cd82f9984f4d29` |
| Output SHA-256 | `e497d6dd0683c66fb50bb7766533ed197e1cd5f5ce8179061257431bef0676d1` |

The workbook stores every value as text. Timestamps carry a `Z` suffix and seven fractional digits (for example `2026-05-19T17:10:55.4184785Z`); the parser converts them to UTC with microsecond precision, so the seventh digit (100 ns) is not used.

Values the workbook already contains and that are kept as recorded:

| Column | Zero values | Empty cells |
| --- | ---: | ---: |
| Suhu (C) | 1 | 0 |
| Kelembaban (%) | 2 | 0 |
| Tegangan (V) | 2,811 | 0 |
| Arus (A) | 1,178 | 0 |
| Daya (W) | 2,812 | 0 |
| Jumlah Orang | 67,349 | 2 |

**Zero electrical values are not changed.** The ESP32 firmware reports power as voltage × current and sets it to 0 when the current is below 0.1 A or a sensor is reported as disconnected, so a zero is what the measurement system recorded. The validation stage flags implausible values; it does not replace them.

## Step 2 — Occupancy while the camera was not running

| | |
| --- | --- |
| Script | [`scripts/mask_camera_inactive.py`](../scripts/mask_camera_inactive.py) |
| Rule | Rows recorded before the first non-zero occupancy reading are treated as camera-inactive; their occupancy is set to missing. |
| Cut-off | 2026-05-22 17:11:19.038 UTC (2026-05-23 00:11 WIB) |
| Reason | The author confirms that the Raspberry Pi camera was not switched on before this time. The cloud ingestion code stores an absent camera block as 0 (`people_count \|\| 0`), so these zeros mean "no camera data", not "no people". |
| Records affected | 67,351 occupancy values set to missing: 67,349 were 0 and 2 were already empty. No non-zero value was affected. |
| Values generated | 0 |
| Other columns | Unchanged |

From the cut-off onward the workbook contains no zero occupancy: 21,613 readings of 3, 3,195 of 5 and 1 of 1 (24,809 rows).

The script writes two files:

- `sensor_data_workbook_masked.csv`: the whole recording with the masked occupancy, kept for inspection.
- `sensor_data_camera_window.csv`: only the 24,809 rows from the cut-off onward. The camera-active-period analysis uses this file, because the chronological split is computed over the whole timeline and would otherwise place all missing occupancy in the training set.

The full-recording analysis uses the unmasked file from step 1. Its test period (2026-05-23 03:47–18:22 UTC) lies entirely after the cut-off, so its test occupancy and decision-support results use recorded camera values only.

## Step 3 — Pipeline

The stages in `src/` run with the settings in [`configs/`](../configs/). They validate the schema, types, ranges and timestamps, build a one-minute UTC grid (bins without telemetry stay missing), compute non-future features and the `t + 30 min` target, split chronologically 70/15/15, fit the models and apply the decision rules. Each stage reports the records it excludes and why; see `results/*/tables/sample_exclusion_summary.csv` and `preprocessing_report.csv`.

Run all three steps with:

```bash
bash scripts/run_primary_pipeline.sh /path/to/sensor_data_export_2026-05-17_to_2026-05-23.xlsx
```

## What this replaces

Earlier analyses used a CSV prepared by a collaborator from the same workbook. The tool and rules used for it are not available. Compared with the workbook, it had every timestamp shifted back by 84 days 17:56:12, 79,280 of 92,160 occupancy values changed and the zero electrical values replaced. Those analyses are withdrawn; see [withdrawn/](../withdrawn/README.md).
