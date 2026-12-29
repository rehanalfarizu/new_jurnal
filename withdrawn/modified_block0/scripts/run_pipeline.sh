#!/usr/bin/env bash
# Menjalankan ulang pipeline resmi (README.md, Tahap 2-6) pada data 4 hari (blok 0).
# Kode yang dipanggil: modul asli di src/ tanpa modifikasi. Hanya path input/output
# dan konfigurasi yang diarahkan ke eksperimen_4hari/.
# Jalankan dari root repo: bash eksperimen_4hari/scripts/run_pipeline.sh
set -euo pipefail

E=eksperimen_4hari
IN=$E/data/sensor_data_block0.csv
CFG=$E/configs/experiment.yaml
FEAT=$E/configs/features.yaml
DS=$E/configs/decision_support.yaml
T=$E/results/tables
M=$E/results/metrics
F=$E/results/figures
P=$E/results/processed
LOG=$E/results/logs
mkdir -p "$T" "$M" "$F" "$P" "$LOG"
export MPLCONFIGDIR="${TMPDIR:-/tmp}/mpl"

echo "[Tahap 2] explore"
python3 -m src.preprocessing.cli --config "$CFG" explore --input "$IN" --output-dir "$T" > "$LOG/stage2_explore.json"

echo "[Tahap 2] preprocess (canonical CSV)"
python3 -m src.preprocessing.cli --config "$CFG" preprocess --input "$IN" --output "$P/canonical_sensor_data.csv" > "$LOG/stage2_preprocess.json"

echo "[Tahap 3] forecasting foundation (Persistence + Ridge)"
python3 -m src.forecasting.cli --input "$IN" --config "$CFG" --features-config "$FEAT" \
  --processed-output "$P/modeling_1min.csv" --tables-dir "$T" --metrics-dir "$M" --figures-dir "$F" \
  > "$LOG/stage3_forecasting.json"

echo "[Tahap 4] occupancy ablation"
python3 -m src.forecasting.occupancy_cli --input "$IN" --config "$CFG" --features-config "$FEAT" \
  --processed-output "$P/modeling_1min.csv" --tables-dir "$T" --metrics-dir "$M" --figures-dir "$F" \
  > "$LOG/stage4_ablation.json"

echo "[Tahap 5] canonical twin state evaluation"
python3 -m src.twin_state.cli --input "$IN" --config "$CFG" --tables-dir "$T" --metrics-dir "$M" \
  > "$LOG/stage5_canonical.json"

echo "[Tahap 6] decision support"
python3 -m src.decision_support.cli \
  --predictions "$M/occupancy_ablation_test_predictions.csv" \
  --modeling-state "$P/modeling_1min.csv" \
  --experiment-config "$CFG" --decision-config "$DS" \
  --device-summary "$T/device_summary.csv" \
  --stage4-manifest "$M/occupancy_ablation_manifest.json" \
  --stage5-manifest "$M/canonical_state_evaluation_manifest.json" \
  --tables-dir "$T" --metrics-dir "$M" --figures-dir "$F" \
  > "$LOG/stage6_decision_support.json"

echo "Selesai."
