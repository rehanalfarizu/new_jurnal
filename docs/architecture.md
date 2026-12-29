# Analysis architecture and manuscript map

All results come from the original field recording (the Azure export workbook), converted verbatim and, for occupancy, masked while the camera was off. See [data preparation](data_preparation.md), [data provenance](data_provenance.md) and [verification](reproducibility.md). The withdrawn replay is described in [withdrawn/](../withdrawn/README.md).

## Two branches from the source recording

```text
Source workbook → verbatim CSV (→ camera mask) → schema, quality, and timestamp checks
├── Canonical branch
│   └── Per-row state → schema, completeness, preservation, and determinism checks
└── Modeling branch
    └── UTC one-minute grid
        ├── Backward-looking features and exact t+30 target
        │   └── Chronological split → baselines and occupancy ablation
        │       └── Held-out occupancy-aware forecast at t+30 ─┐
        └── Current minute state at t ─────────────────────────┤
                                    One-to-one UTC timestamp join
                                                ↓
                                     Rule traces for human review
```

Both branches read the same source fields. The canonical transformer normalizes the source timestamp, maps values into the schema, and carries quality and provenance metadata. Room identity remains unresolved and staleness is unavailable. The minute-grid code reads the CSV directly, checks the expected header and chronological ordering, and parses the values it aggregates. No serialized canonical object or canonical CSV is required for forecasting.

The minute grid uses arithmetic means for temperature, humidity, voltage, current, and the outlet power proxy. Occupancy uses the last valid integer observation in the minute. Empty minutes stay missing. The target bin starts exactly 30 minutes after the origin bin starts. The effective lead is about 29 minutes after the origin bin closes. The pipeline uses a chronological 70/15/15 grid split, excludes targets crossing partition boundaries and horizons crossing gaps, fits scaling on training data, and selects Ridge alpha by validation MAE.

## Decision-support inputs and rules

[`load_decision_support_inputs`](../src/decision_support/evaluation.py) matches `occupancy_ablation_test_predictions.csv` to `modeling_1min.csv` on `timestamp_utc` and checks that occupancy agrees across inputs. It uses `treatment_prediction_w` as the forecast and gets current power proxy, temperature, humidity, and occupancy from the minute state. It reads room and schema metadata from `configs/experiment.yaml` and the device ID from `device_summary.csv`. The evaluator also uses the ablation and canonical-evaluation manifests for provenance. It computes `forecast_delta_w` as forecast minus current power proxy.

| Rule | Trigger and role of the forecast |
| --- | --- |
| `DS-RULE-000` | Invalid input immediately produces a review trace. The common validation gate requires a valid forecast before the engine evaluates active rules. |
| `DS-RULE-001` | Zero occupancy and either current or forecast proxy above 40 on the source scale. Not triggered in either test set, which lies after the camera started and contains no zero occupancy. |
| `DS-RULE-002` | Forecast minus current proxy above 2 on the source scale. This trigger requires the forecast. 0 samples in the full-recording test set; 8 of 136 in the camera-active period. |
| `DS-RULE-003` | Positive occupancy and temperature above 32 °C or humidity above 75%. Its trigger uses only current state. It produced all 299 active recommendations in the full-recording test set. |
| `DS-RULE-004` | Normal-monitoring fallback when valid inputs trigger no active rule. |

The [rule engine](../src/decision_support/engine.py) records all triggered rules in evaluation order. The [configured thresholds](../configs/decision_support.yaml) define research scenarios. The evaluation ends with traceable recommendations for human review. Live synchronization, device control, and operational outcomes are outside its scope.

## Manuscript-to-code map

Paths are relative to each results folder; the full-recording files are linked. Table and figure numbers follow the revised manuscript's order of results (data, canonical state, forecasting, occupancy, decision support).

| Manuscript item | Implementation and entry point | Evidence |
| --- | --- | --- |
| Data preparation (Section 2.1, Figure 2) | [`xlsx_to_csv.py`](../scripts/xlsx_to_csv.py), [`remove_test_messages.py`](../scripts/remove_test_messages.py), [`mask_camera_inactive.py`](../scripts/mask_camera_inactive.py) | [Conversion audit](../results/full_recording/metrics/workbook_conversion_audit.json), [test-message audit](../results/full_recording/metrics/test_message_audit.json), [camera mask audit](../results/full_recording/metrics/camera_mask_audit.json), [data preparation](data_preparation.md) |
| Dataset and schema | [`analyze_dataset`](../src/preprocessing/pipeline.py), `python -m src.preprocessing.cli explore` | [Dataset summary](../results/full_recording/tables/dataset_summary.csv), [schema](../results/full_recording/tables/column_schema.csv), [data quality](../results/full_recording/tables/data_quality_summary.csv), [gaps](../results/full_recording/tables/temporal_gaps.csv) |
| Canonical twin state checks | [`CanonicalStateTransformer.transform`](../src/twin_state/canonical.py), [`evaluate_canonical_state`](../src/twin_state/evaluation.py), `python -m src.twin_state.cli` | [Field mapping](../results/full_recording/tables/canonical_field_mapping.csv), [canonical evaluation](../results/full_recording/tables/canonical_state_evaluation.csv) |
| Split and forecasting vs persistence | [`resample_sensor_csv`, `add_power_target`](../src/features/time_series.py), [`build_temporal_split`](../src/evaluation/temporal.py), [`fit_ridge_with_validation`](../src/forecasting/pipeline.py), `python -m src.forecasting.cli` | [Split](../results/full_recording/tables/temporal_split.csv), [predictions](../results/full_recording/metrics/test_predictions.csv), [metrics](../results/full_recording/metrics/forecast_metrics.csv), [figures](../results/full_recording/figures/) |
| Occupancy ablation | [`run_occupancy_ablation`, `moving_block_bootstrap_paired_improvement`](../src/forecasting/occupancy_ablation.py), `python -m src.forecasting.occupancy_cli` | [Ablation predictions](../results/full_recording/metrics/occupancy_ablation_test_predictions.csv), [metrics](../results/full_recording/metrics/occupancy_ablation_metrics.csv), [bootstrap](../results/full_recording/metrics/occupancy_ablation_bootstrap.csv), [fair-ablation check](../results/full_recording/tables/fair_ablation_check.csv); camera-active period in [`results/camera_active_period/`](../results/camera_active_period/) |
| Decision support | [`run_decision_support_evaluation`](../src/decision_support/evaluation.py), [`DecisionSupportEngine.evaluate`](../src/decision_support/engine.py), `python -m src.decision_support.cli` | [Rule summary](../results/full_recording/tables/decision_support_rule_summary.csv), [scenarios](../results/full_recording/tables/decision_support_scenarios.csv), [consistency checks](../results/full_recording/tables/decision_support_consistency.csv) |

All stages run in order with [`scripts/run_primary_pipeline.sh`](../scripts/run_primary_pipeline.sh).
