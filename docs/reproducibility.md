# Verification and reproducibility

The round 2 manuscript reports the four-day recording as the primary evaluation. The public `results/` directory and both experiment tags contain replay outputs. The replay repeats the same source records on a shifted timeline. Its chronological partitions contain repeated source segments, which limits what the replay scores establish about performance on an independent recording.

## Verify the stored replay artifacts

- [`experiment-v1.0`](https://github.com/rehanalfarizu/new_jurnal/tree/experiment-v1.0) freezes the replay code, configuration, and experiment artifacts at commit `83433e4`.
- [`experiment-v1.0-evidence`](https://github.com/rehanalfarizu/new_jurnal/tree/experiment-v1.0-evidence) adds verification scripts and tables at commit `ca1c8b4`. It retains the replay results from the first tag.

Use a separate checkout because `verify_reproduction.py` writes `results/tables/reproduction_check.csv` and `results/metrics/reproduction_check.json`. The commands below use Python 3.11, as in CI.

```bash
REPLAY_COPY="$(mktemp -d)"
git clone --depth 1 --branch experiment-v1.0-evidence --single-branch \
  https://github.com/rehanalfarizu/new_jurnal.git "$REPLAY_COPY"
cd "$REPLAY_COPY"
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/verify_reproduction.py
```

The script recalculates test MAE, RMSE, R², and the observed paired MAE improvement from frozen predictions. It checks the stored values at a tolerance of `1e-9`. The frozen verification covers 16 comparisons across 18,126 replay test samples. It does not refit models, recompute the bootstrap interval, regenerate the minute grid, or rerun canonical and decision-support evaluations.

Review the [canonical summary](../results/tables/canonical_state_evaluation.csv), [bootstrap summary](../results/metrics/occupancy_ablation_bootstrap.csv), and [decision-support scenarios](../results/tables/decision_support_scenarios.csv) as separate saved evidence. The scenario file contains the values and rule identifiers needed to check rule counts and distinguish whether `DS-RULE-001` crossed its threshold on current power, forecast power, or both. For schema inspection, use the existing [public excerpt and manifest](evidence/). Use synthetic data for a demo that needs additional rows.

The [consolidated reviewer notebook](../notebooks/00_complete_research_workflow.ipynb) provides a walkthrough of stored replay evidence and can run in its default mode without the full telemetry CSV. The repository's unit test command is `python -m unittest discover -s tests -v`. Run it in the disposable checkout as well, since the reproduction test invokes the report-writing script.

## Check the original recording's reported results

The manuscript reports the original recording's aggregate results, including the hourly profile, canonical checks, held-out metrics, and rule counts. Contact the corresponding author to request the supporting aggregate files and analysis scripts. The public tags provide no four-day prediction bundle for independent metric recomputation. The local four-day profile and bootstrap sensitivity scripts are outside those tags.

The full recording was collected in a private residence. Access requires the author's authorization and is subject to privacy restrictions. The public excerpt supports inspection of the schema and illustrates the start of the recording. It is too short to reproduce the split, fit the models, or check the full evaluation.

## Rerun from authorized input

A rerun of the core evaluation requires the authorized 92,160-record original CSV, its expected checksum and configuration from the author, and the pinned Python dependencies. For a replay rerun, obtain the matching replay CSV under the same access restrictions and use the checksum identified by the replay manifest. Keep authorized CSVs and generated telemetry outside the public checkout.

From the code checkout, activate a Python 3.11 environment with the packages in `requirements.txt` installed. Set `CSV` to the absolute path of the authorized original recording and verify its checksum against the corresponding input manifest before running. The stages below use the repository's experiment settings and direct every output to a separate run directory. The baseline and ablation use separate output paths because both write a minute grid.

```bash
CSV="/absolute/path/to/authorized-original.csv"
RUN_DIR="$(mktemp -d)"
ABLATION_DIR="$RUN_DIR/ablation"
BASELINE_DIR="$RUN_DIR/baseline"

python -m src.preprocessing.cli explore \
  --input "$CSV" --output-dir "$RUN_DIR/exploration"

python -m src.forecasting.cli --input "$CSV" \
  --processed-output "$BASELINE_DIR/modeling_1min.csv" \
  --tables-dir "$BASELINE_DIR/tables" --metrics-dir "$BASELINE_DIR/metrics" \
  --figures-dir "$BASELINE_DIR/figures"

python -m src.forecasting.occupancy_cli --input "$CSV" \
  --processed-output "$ABLATION_DIR/modeling_1min.csv" \
  --tables-dir "$ABLATION_DIR/tables" --metrics-dir "$ABLATION_DIR/metrics" \
  --figures-dir "$ABLATION_DIR/figures"

python -m src.twin_state.cli --input "$CSV" \
  --tables-dir "$RUN_DIR/canonical/tables" --metrics-dir "$RUN_DIR/canonical/metrics"

python -m src.decision_support.cli \
  --predictions "$ABLATION_DIR/metrics/occupancy_ablation_test_predictions.csv" \
  --modeling-state "$ABLATION_DIR/modeling_1min.csv" \
  --device-summary "$RUN_DIR/exploration/device_summary.csv" \
  --stage4-manifest "$ABLATION_DIR/metrics/occupancy_ablation_manifest.json" \
  --stage5-manifest "$RUN_DIR/canonical/metrics/canonical_state_evaluation_manifest.json" \
  --tables-dir "$RUN_DIR/decisions/tables" --metrics-dir "$RUN_DIR/decisions/metrics" \
  --figures-dir "$RUN_DIR/decisions/figures"
```

The optional `python -m src.preprocessing.cli preprocess --input "$CSV" --output "$RUN_DIR/canonical_sensor_data.csv"` exports a flat canonical CSV for inspection. The core forecasting and decision-support commands above do not require it.

The core stages use the configured 1,440-sample bootstrap block. On the four-day recording, the 783 usable test samples make the capped block span the entire test sequence, yielding identical interval endpoints. Reproducing the manuscript's additional 30-, 60-, 120-, and 240-sample sensitivity analysis and original hourly profile requires the corresponding author-provided scripts and inputs. These requirements also apply when verifying the complete manuscript evaluation from source data.
