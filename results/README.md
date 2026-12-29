# Results of the primary analysis

Every file here is written by [`scripts/run_primary_pipeline.sh`](../scripts/run_primary_pipeline.sh) from the source workbook; nothing is edited by hand. The per-minute grid and the canonical CSV (`processed/`) and the CLI logs (`logs/`) are not published because they contain the full recording or local paths.

| Folder | Input | Period | Train / validation / test samples |
| --- | --- | --- | --- |
| [`full_recording/`](full_recording/) | All 92,160 workbook rows, unmodified | 2026-05-19 17:10 – 05-23 18:22 UTC | 3,932 / 701 / 784 |
| [`camera_active_period/`](camera_active_period/) | 24,809 rows from the first camera reading onward | 2026-05-22 17:11 – 05-23 18:22 UTC | 964 / 196 / 136 |

`full_recording/` holds the main results. `camera_active_period/` checks whether occupancy can be evaluated once the camera was running; see [data preparation](../docs/data_preparation.md) for why it is a separate run.

## Where to find each result

| Result | File (in each folder) |
| --- | --- |
| Data preparation audits | `metrics/workbook_conversion_audit.json`, `metrics/camera_mask_audit.json` (full recording only) |
| Dataset profile, schema, quality | `tables/dataset_summary.csv`, `column_schema.csv`, `data_quality_summary.csv`, `missing_values.csv`, `range_validation.csv`, `temporal_gaps.csv` |
| Canonical twin state | `tables/canonical_state_evaluation.csv`, `canonical_field_mapping.csv`, `digital_twin_data_quality.csv`, `metrics/canonical_state_evaluation_manifest.json` |
| Modeling dataset and split | `tables/modeling_dataset_summary.csv`, `sample_exclusion_summary.csv`, `temporal_split.csv`, `feature_definition.csv` |
| Forecasting vs persistence | `metrics/forecast_metrics.csv`, `tables/baseline_model_comparison.csv`, `metrics/test_predictions.csv`, `metrics/forecast_run_manifest.json` |
| Uncertainty of Ridge vs persistence | `metrics/bootstrap_persistence_comparison.csv` (blocks of 30, 60, 120 samples) |
| Occupancy ablation | `metrics/occupancy_ablation_metrics.csv`, `occupancy_ablation_bootstrap.csv`, `occupancy_ablation_test_predictions.csv`, `tables/fair_ablation_check.csv`, `occupancy_level_error.csv` |
| Decision support | `tables/decision_support_rule_summary.csv`, `decision_support_scenarios.csv`, `decision_support_consistency.csv`, `metrics/decision_support_manifest.json` |
| Figures | `figures/*.png` |

## Summary

| Test-set result | Full recording | Camera-active period |
| --- | ---: | ---: |
| Persistence MAE (W) | **1.255** | **0.958** |
| Ridge, non-occupancy MAE (W) | 1.955 | 1.086 |
| Ridge, with occupancy MAE (W) | 1.955 | 1.086 |
| Ridge, power history only MAE (W) | 2.555 | 1.036 |
| Occupancy values in training data | 0 only | 3 only |
| MAE(Ridge, non-occupancy) − MAE(persistence), 95% CI, 30-min blocks | 0.700 [0.338, 1.162] W | 0.128 [−0.628, 0.649] W |
| Active recommendations | 304 of 784 (all `DS-RULE-003`) | 8 of 136 (all `DS-RULE-002`) |

On the full recording persistence is more accurate than every Ridge model for all three block lengths (all intervals above zero). In the camera-active period every interval includes zero: with 136 test samples the data cannot separate persistence from Ridge. Its 120-sample result rests on only two blocks and should not be read as more precise.

In both runs the occupancy model equals its control to within 10⁻¹³ W because occupancy is constant in the training data, so the bootstrap interval of the MAE difference is degenerate. The configured bootstrap block (1,440 samples) is capped at the test-set length in both runs.
