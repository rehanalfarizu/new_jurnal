# Analysis architecture and manuscript map

The round 2 manuscript uses the four-day recording as the primary evaluation. The replay checks canonical transformation at higher volume and provides descriptive forecast and decision-support comparisons. The tracked experimental artifacts under `results/` and the tags `experiment-v1.0` and `experiment-v1.0-evidence` cover the replay. See [data provenance](data_provenance.md) and [verification and data access](reproducibility.md).

## Two branches from the historical CSV

```text
Historical CSV → schema, quality, and timestamp checks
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
| `DS-RULE-001` | Zero occupancy and either current or forecast proxy above 40 on the source scale. Current power alone was sufficient in all 45 replay cases. |
| `DS-RULE-002` | Forecast minus current proxy above 2 on the source scale. This trigger requires the forecast and occurred in 45 replay samples and zero original-recording samples. |
| `DS-RULE-003` | Positive occupancy and temperature above 32 °C or humidity above 75%. Its trigger uses only current state. It produced all 305 active recommendations on the original recording. |
| `DS-RULE-004` | Normal-monitoring fallback when valid inputs trigger no active rule. |

The [rule engine](../src/decision_support/engine.py) records all triggered rules in evaluation order. The [configured thresholds](../configs/decision_support.yaml) define research scenarios. The evaluation ends with traceable recommendations for human review. Live synchronization, device control, and operational outcomes are outside its scope.

## Round 2 manuscript-to-code map

Commands below identify the available entry points. Use the isolated output paths in the [rerun guide](reproducibility.md#rerun-from-authorized-input) when executing a stage. The table names public replay evidence where available.

| Manuscript item | Implementation and entry point | Evidence and coverage |
| --- | --- | --- |
| Tables 1 and 2, dataset and schema | [`analyze_dataset`](../src/preprocessing/pipeline.py), `python -m src.preprocessing.cli explore --input "$CSV"` | [Replay dataset summary](../results/tables/dataset_summary.csv), [schema](../results/tables/column_schema.csv), and [public excerpt manifest](evidence/raw_dataset_sample_manifest.json). The excerpt illustrates the schema. It covers a small portion of the recording. |
| Figure 1, hourly profile of the original recording | The four-day hourly-profile analysis and figure script are available by request to the corresponding author. The public [`build_hourly_profile.py`](../scripts/build_hourly_profile.py) computes hourly tables for the replay when supplied the matching input at its expected path. | The original hourly profile is reported in Figure 1. [`hourly_profile.csv`](../results/tables/hourly_profile.csv) is the stored replay profile. |
| Figure 2 and Table 4, workflow and canonical checks | [`CanonicalStateTransformer.transform`](../src/twin_state/canonical.py) and [`evaluate_canonical_state`](../src/twin_state/evaluation.py), `python -m src.twin_state.cli --input "$CSV"` | [Field mapping](../results/tables/canonical_field_mapping.csv) and [canonical evaluation](../results/tables/canonical_state_evaluation.csv) cover the replay. The manuscript also reports the original recording's checks. |
| Tables 3 and 5, split and held-out forecast performance | [`resample_sensor_csv` and `add_power_target`](../src/features/time_series.py), [`build_temporal_split`](../src/evaluation/temporal.py), and [`fit_ridge_with_validation`](../src/forecasting/pipeline.py), `python -m src.forecasting.cli --input "$CSV"` | [Replay split](../results/tables/temporal_split.csv), [predictions](../results/metrics/test_predictions.csv), and [metrics](../results/metrics/forecast_metrics.csv). The four-day outputs are available by request. |
| Table 5 and Figures 5 and 6, paired ablation and occupancy-level MAE | [`run_occupancy_ablation` and `moving_block_bootstrap_paired_improvement`](../src/forecasting/occupancy_ablation.py), `python -m src.forecasting.occupancy_cli --input "$CSV"`. The [publication figure utility](../scripts/generate_publication_figures.py) plots the ablation and occupancy-level summaries. | [Replay ablation predictions](../results/metrics/occupancy_ablation_test_predictions.csv), [bootstrap summary](../results/metrics/occupancy_ablation_bootstrap.csv), and [MAE by occupancy](../results/tables/occupancy_level_error.csv). Request the four-day sensitivity scripts and outputs from the author. |
| Figures 3 and 4, observed versus predicted and residuals | [`_forecast_diagnostics`](../scripts/generate_publication_figures.py), `python scripts/generate_publication_figures.py --repository-root "$REPLAY_COPY"` | [Replay forecast and residual figures](../paper/figures/). Residuals use predicted minus observed. |
| Table 6 and Figures 7 and 8, rule frequencies and traces | [`run_decision_support_evaluation`](../src/decision_support/evaluation.py) and [`DecisionSupportEngine.evaluate`](../src/decision_support/engine.py), `python -m src.decision_support.cli` with matched inputs. [Publication figure utilities](../scripts/generate_publication_figures.py) read the stored replay traces. | [Replay rule summary](../results/tables/decision_support_rule_summary.csv), [scenarios](../results/tables/decision_support_scenarios.csv), and [consistency checks](../results/tables/decision_support_consistency.csv). The figures use replay outputs. Table 6 also reports the original recording. |

The public figure utility uses earlier figure numbering internally. Match the content and source filenames to the round 2 captions. The utility writes its figure outputs under `paper/figures/` in the supplied checkout. The mapping identifies the inputs and plotting code. It does not attest to byte-for-byte reproduction of the figures embedded in the manuscript.
