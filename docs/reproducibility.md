# Verification and reproducibility

The primary analysis uses one private field recording, the Azure export workbook `sensor_data_export_2026-05-17_to_2026-05-23.xlsx`. What can be checked depends on whether you have access to it.

## Without the workbook

Everything except the per-minute data is published in [results/](../results/README.md):

- **Metrics from predictions.** `results/*/metrics/test_predictions.csv` and `occupancy_ablation_test_predictions.csv` contain every held-out prediction with its observed target, so MAE, RMSE and R² can be recomputed with any tool and compared with `forecast_metrics.csv` and `occupancy_ablation_metrics.csv`.
- **Decision-support counts.** `results/*/tables/decision_support_scenarios.csv` lists each test sample with its inputs, triggered rule and threshold trace, so the counts in `decision_support_rule_summary.csv` can be recounted.
- **Data preparation.** The audit files `workbook_conversion_audit.json`, `test_message_audit.json` and `camera_mask_audit.json` record the rules, record counts and SHA-256 checksums of the workbook and of each derived CSV. The scripts that produced them are [`scripts/xlsx_to_csv.py`](../scripts/xlsx_to_csv.py), [`scripts/remove_test_messages.py`](../scripts/remove_test_messages.py) and [`scripts/mask_camera_inactive.py`](../scripts/mask_camera_inactive.py).
- **Code.** The unit tests check the transformation, feature, split, model and rule logic on synthetic data:

```bash
python3.11 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## With the workbook

The recording was made in a private home. The editor can be given confidential access for verification on request to the corresponding author. Check the file first:

```bash
shasum -a 256 sensor_data_export_2026-05-17_to_2026-05-23.xlsx
# dd8b5028eda7bca0265da4ada881e1ed1f1ec84afb6b6f0a33cd82f9984f4d29
```

Then rerun the whole analysis from the repository root:

```bash
bash scripts/run_primary_pipeline.sh /path/to/sensor_data_export_2026-05-17_to_2026-05-23.xlsx
```

The script converts the workbook, applies the camera mask, and runs stages 2–6 for the full recording and for the camera-active period. It writes the private CSVs to `data/source/` (git-ignored) and overwrites `results/`. With the pinned dependencies in `requirements.txt` the metric values are identical; manifests differ only in their generation time and git commit. `git diff results/` shows what changed.

The individual stages can also be run on their own; the commands are in the script.

## Withdrawn analyses

The replay and modified-block results are withdrawn; see [withdrawn/](../withdrawn/README.md). `tests/test_reproduction.py` still recomputes the archived replay metrics from the archived predictions as an integrity check of the archive. The replay notebooks are archived as they were and are not maintained.
