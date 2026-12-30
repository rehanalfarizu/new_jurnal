# A Canonical-State Digital Twin Framework for Occupancy-Aware Smart-Room Decision Support and Power Forecasting

This repository contains the code, configuration and published results of an offline digital twin for a residential living room. It evaluates three things on one field recording:

1. whether a canonical twin state preserves the recorded telemetry;
2. how well 30-minute-ahead forecasts of an outlet power proxy compare with persistence, and whether occupancy can be shown to add predictive value;
3. which transparent rules turn the current state, occupancy and forecast into recommendations for human review.

## Data: one original field recording

| Item | Value |
| --- | --- |
| Source | Azure export workbook `sensor_data_export_2026-05-17_to_2026-05-23.xlsx` |
| SHA-256 (workbook) | `dd8b5028eda7bca0265da4ada881e1ed1f1ec84afb6b6f0a33cd82f9984f4d29` |
| Records | 92,160 rows, 8 columns, one gateway (`RASPBERRY_PI_GATEWAY_001`); 92,158 analyzed after removing 2 manual test messages |
| Period | 2026-05-19 17:40 UTC to 2026-05-23 18:22 UTC (4.03 days) |
| Camera | Not running before 2026-05-22 17:11:19 UTC; occupancy recorded only for the last ~25 hours |

The recording was made in a private home and is not published. The editor can be given confidential access to the workbook for verification; its checksum above identifies the file. Every step from the workbook to the analyzed file is listed in [data preparation](docs/data_preparation.md): cell values are copied verbatim, two manual test messages sent by the first author are removed, and occupancy is marked missing while the camera was off (camera-active analysis). No value is filled in or generated.

## Main results

All results come from the original recording. Chronological split 70/15/15; held-out test set of 779 one-minute samples.

| 30-minute-ahead power forecast | Test MAE (W) | Test R² |
| --- | ---: | ---: |
| **Persistence** | **1.246** | 0.324 |
| Ridge, non-occupancy features | 1.935 | −0.360 |
| Ridge, with occupancy features | 1.935 | −0.360 |
| Ridge, power history only | 2.548 | −1.147 |

- **Canonical twin state:** 92,158 of 92,158 records transformed and schema-conforming; 0 of 737,263 source values changed.
- **Forecasting:** persistence is the strongest model. No Ridge model outperforms it. Keeping the two test messages changes no conclusion ([sensitivity run](results/README.md)).
- **Occupancy:** its forecasting contribution cannot be tested on this recording. Occupancy is constant in the training data (0 before the camera started; 3 in the camera-active period), so the occupancy model is identical to its control.
- **Decision support:** 299 of 779 test samples received an active recommendation, all from the occupied-room environmental rule (`DS-RULE-003`), which uses recorded occupancy. No active recommendation in the full-recording test set used the forecast.

Full tables, predictions and figures: [results/](results/README.md).

## Withdrawn results

Earlier versions of the manuscript reported results from a 22-fold replay of a modified copy of this recording (2,027,520 rows over 89.09 days). Those results are withdrawn. They are archived, unchanged and clearly labelled, in [withdrawn/](withdrawn/README.md), together with an explanation of what was wrong with them. The tags `experiment-v1.0` and `experiment-v1.0-evidence` belong to the withdrawn replay.

## Repository map

| Path | Contents |
| --- | --- |
| [scripts/](scripts/) | Primary analysis: workbook conversion, camera mask, full pipeline run |
| [src/](src/) | Preprocessing, canonical twin state, features, forecasting, temporal evaluation, decision rules |
| [configs/](configs/) | Experiment, feature and rule settings used for the primary analysis |
| [results/](results/README.md) | Published tables, metrics, test predictions and figures of the primary analysis |
| [docs/](docs/) | Provenance, data preparation, architecture, canonical state, reproducibility, limitations |
| [data/](data/README.md) | Data dictionary; the private recording is placed locally in `data/source/` |
| [tests/](tests/) | Unit tests (`python -m unittest discover -s tests -v`) |
| [withdrawn/](withdrawn/README.md) | Withdrawn replay and modified-block analyses, kept for transparency |

## Reproduce

With authorized access to the workbook and Python 3.11:

```bash
python -m pip install -r requirements.txt
bash scripts/run_primary_pipeline.sh /path/to/sensor_data_export_2026-05-17_to_2026-05-23.xlsx
```

This regenerates everything under `results/`. See [reproducibility](docs/reproducibility.md) for what can be checked without the workbook.
