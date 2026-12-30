# Results of the primary analysis

Every file here is written by [`scripts/run_primary_pipeline.sh`](../scripts/run_primary_pipeline.sh) from the source workbook; nothing is edited by hand. The per-minute grid and the canonical CSV (`processed/`) and the CLI logs (`logs/`) are not published because they contain the full recording or local paths.

| Folder | Input | Period | Train / validation / test samples |
| --- | --- | --- | --- |
| [`full_recording/`](full_recording/) | 92,158 workbook rows: all 92,160 except the 2 manual test messages, values unmodified | 2026-05-19 17:40 – 05-23 18:22 UTC | 3,941 / 697 / 779 |
| [`camera_active_period/`](camera_active_period/) | 24,808 rows from the first camera reading onward | 2026-05-22 17:11 – 05-23 18:22 UTC | 964 / 196 / 136 |
| [`sensitivity_with_test_messages/`](sensitivity_with_test_messages/) | All 92,160 workbook rows, test messages kept (sensitivity check only) | 2026-05-19 17:10 – 05-23 18:22 UTC | 3,932 / 701 / 784 |

`full_recording/` holds the main results. `sensitivity_with_test_messages/` repeats them with the two test messages kept; it is not a primary result. `camera_active_period/` checks whether occupancy can be evaluated once the camera was running; see [data preparation](../docs/data_preparation.md) for why it is a separate run.

## Where to find each result

| Result | File (in each folder) |
| --- | --- |
| Data preparation audits | `metrics/workbook_conversion_audit.json`, `metrics/test_message_audit.json`, `metrics/camera_mask_audit.json` (full recording only) |
| Dataset profile, schema, quality | `tables/dataset_summary.csv`, `column_schema.csv`, `data_quality_summary.csv`, `missing_values.csv`, `range_validation.csv`, `temporal_gaps.csv` |
| Canonical twin state | `tables/canonical_state_evaluation.csv`, `canonical_field_mapping.csv`, `digital_twin_data_quality.csv`, `metrics/canonical_state_evaluation_manifest.json` |
| Modeling dataset and split | `tables/modeling_dataset_summary.csv`, `sample_exclusion_summary.csv`, `temporal_split.csv`, `feature_definition.csv` |
| Forecasting vs persistence | `metrics/forecast_metrics.csv`, `tables/baseline_model_comparison.csv`, `metrics/test_predictions.csv`, `metrics/forecast_run_manifest.json` |
| Uncertainty of Ridge vs persistence | `metrics/bootstrap_persistence_comparison.csv` (blocks of 30, 60, 120 samples) |
| Occupancy ablation | `metrics/occupancy_ablation_metrics.csv`, `occupancy_ablation_bootstrap.csv`, `occupancy_ablation_test_predictions.csv`, `tables/fair_ablation_check.csv`, `occupancy_level_error.csv` |
| Decision support | `tables/decision_support_rule_summary.csv`, `decision_support_scenarios.csv`, `decision_support_consistency.csv`, `metrics/decision_support_manifest.json` |
| Figures | `figures/*.png` |

## Summary

| Test-set result | Full recording | Camera-active period | Sensitivity: test messages kept |
| --- | ---: | ---: | ---: |
| Test samples | 779 | 136 | 784 |
| Persistence MAE (W) | **1.246** | **0.926** | **1.255** |
| Ridge, non-occupancy MAE (W) | 1.935 | 1.131 | 1.955 |
| Ridge, with occupancy MAE (W) | 1.935 | 1.131 | 1.955 |
| Ridge, power history only MAE (W) | 2.548 | 1.077 | 2.555 |
| Occupancy values in training data | 0 only | 3 only | 0 only |
| MAE(Ridge, non-occupancy) − MAE(persistence), 95% CI, 30-min blocks | 0.689 [0.331, 1.154] W | 0.205 [−0.565, 0.748] W | 0.700 [0.338, 1.162] W |
| Active recommendations | 299 of 779 (all `DS-RULE-003`) | 8 of 136 (all `DS-RULE-002`) | 304 of 784 (all `DS-RULE-003`) |

On the full recording persistence is more accurate than every Ridge model for all three block lengths (all intervals above zero). In the camera-active period the 30- and 60-sample intervals include zero: with 136 test samples the data cannot separate persistence from Ridge. Its 120-sample intervals lie just above zero but rest on only two blocks, so they are not evidence of a difference.

Keeping the two test messages changes no conclusion: every MAE moves by at most 0.02 W and persistence remains the most accurate model.

In every run the occupancy model equals its control to within 10⁻¹³ W because occupancy is constant in the training data, so the bootstrap interval of the MAE difference is effectively zero and carries no information about occupancy. The bootstrap uses blocks of 30 samples, and a difference below 10⁻⁹ W is treated as zero because it comes only from floating-point rounding.
