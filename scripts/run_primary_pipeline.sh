#!/usr/bin/env bash
# Primary analysis: source workbook -> CSV -> test messages removed -> camera mask -> stages 2-6.
#
#   bash scripts/run_primary_pipeline.sh <path/to/source_workbook.xlsx>
#
# The workbook is private and is not in the repository. The code in src/ and
# the scientific settings in configs/ are used unchanged.
#
# Outputs
#   data/source/                      private CSVs (git-ignored)
#   results/full_recording/           whole recording (19-23 May 2026)
#   results/camera_active_period/     rows from the first camera reading onward
#   results/sensitivity_with_test_messages/  full recording with the 2 test messages kept
set -euo pipefail

WORKBOOK="${1:?usage: run_primary_pipeline.sh <source_workbook.xlsx>}"
PY="${PYTHON:-python3}"
export MPLCONFIGDIR="${TMPDIR:-/tmp}/mpl"

D=data/source
CFG=configs/experiment.yaml
FEAT=configs/features.yaml
DS=configs/decision_support.yaml

echo "[Prep 1] workbook -> CSV (verbatim cell text)"
"$PY" scripts/xlsx_to_csv.py "$WORKBOOK" "$D/sensor_data_workbook.csv" \
  results/full_recording/metrics/workbook_conversion_audit.json > /dev/null

echo "[Prep 2] remove the manual test messages"
"$PY" scripts/remove_test_messages.py "$D/sensor_data_workbook.csv" "$D/sensor_data_clean.csv" \
  results/full_recording/metrics/test_message_audit.json > /dev/null

echo "[Prep 3] occupancy -> missing while the camera was not running"
"$PY" scripts/mask_camera_inactive.py "$D/sensor_data_clean.csv" \
  "$D/sensor_data_workbook_masked.csv" "$D/sensor_data_camera_window.csv" \
  results/full_recording/metrics/camera_mask_audit.json > /dev/null

run_stages() {
  local IN="$1" R="$2"
  local T=$R/tables M=$R/metrics F=$R/figures P=$R/processed LOG=$R/logs
  mkdir -p "$T" "$M" "$F" "$P" "$LOG"

  echo "  [Stage 2] explore and preprocess"
  "$PY" -m src.preprocessing.cli --config "$CFG" explore --input "$IN" --output-dir "$T" > "$LOG/stage2_explore.json"
  "$PY" -m src.preprocessing.cli --config "$CFG" preprocess --input "$IN" --output "$P/canonical_sensor_data.csv" > "$LOG/stage2_preprocess.json"

  echo "  [Stage 3] forecasting (persistence + Ridge)"
  "$PY" -m src.forecasting.cli --input "$IN" --config "$CFG" --features-config "$FEAT" \
    --processed-output "$P/modeling_1min.csv" --tables-dir "$T" --metrics-dir "$M" --figures-dir "$F" \
    > "$LOG/stage3_forecasting.json"

  echo "  [Stage 4] occupancy ablation"
  "$PY" -m src.forecasting.occupancy_cli --input "$IN" --config "$CFG" --features-config "$FEAT" \
    --processed-output "$P/modeling_1min.csv" --tables-dir "$T" --metrics-dir "$M" --figures-dir "$F" \
    > "$LOG/stage4_ablation.json"

  echo "  [Stage 5] canonical twin state evaluation"
  "$PY" -m src.twin_state.cli --input "$IN" --config "$CFG" --tables-dir "$T" --metrics-dir "$M" \
    > "$LOG/stage5_canonical.json"

  echo "  [Stage 6] decision support"
  "$PY" -m src.decision_support.cli \
    --predictions "$M/occupancy_ablation_test_predictions.csv" \
    --modeling-state "$P/modeling_1min.csv" \
    --experiment-config "$CFG" --decision-config "$DS" \
    --device-summary "$T/device_summary.csv" \
    --stage4-manifest "$M/occupancy_ablation_manifest.json" \
    --stage5-manifest "$M/canonical_state_evaluation_manifest.json" \
    --tables-dir "$T" --metrics-dir "$M" --figures-dir "$F" \
    > "$LOG/stage6_decision_support.json"

  echo "  [Uncertainty] Ridge vs persistence, block bootstrap"
  "$PY" -m scripts.bootstrap_persistence_comparison "$R" > "$LOG/bootstrap_persistence.txt"
}

echo "[Full recording]"
run_stages "$D/sensor_data_clean.csv" results/full_recording

echo "[Camera-active period]"
run_stages "$D/sensor_data_camera_window.csv" results/camera_active_period

echo "[Sensitivity] full recording with the test messages kept"
run_stages "$D/sensor_data_workbook.csv" results/sensitivity_with_test_messages

echo "[Paper] figures and tables"
"$PY" -m scripts.make_paper_figures_tables > /dev/null

echo "Done."
