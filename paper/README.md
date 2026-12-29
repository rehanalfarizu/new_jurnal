# Peta claim–evidence paper

Dokumen JournalISI adalah template format, bukan sumber evidence. Prosa manuscript hanya boleh menggunakan output terverifikasi dari repository. Ringkasan angka terpusat tersedia pada [`results/README.md`](../results/README.md). Hasil replay yang ditarik tidak boleh dikutip; lihat [`withdrawn/`](../withdrawn/README.md).

## RQ1 — Canonical-state evidence

**Pertanyaan:** Bagaimana telemetry lingkungan, listrik, dan occupancy dapat diintegrasikan menjadi Canonical Twin State yang konsisten?

Evidence:

- `docs/canonical_twin_state.md`
- `docs/data_provenance.md`
- `data/data_dictionary.csv`
- `configs/experiment.yaml`
- `results/full_recording/tables/canonical_field_mapping.csv`
- `results/full_recording/tables/canonical_state_evaluation.csv`
- `results/full_recording/tables/digital_twin_data_quality.csv`
- `results/full_recording/metrics/canonical_state_evaluation_manifest.json`

Batas klaim: schema conformity tidak membuktikan physical-to-digital latency, occupancy staleness, atau exact camera-sensor synchronization.

## RQ2 — Forecasting evidence

**Pertanyaan:** Seberapa akurat framework memprediksi power 30 menit ke depan?

Evidence:

- `configs/experiment.yaml`
- `configs/features.yaml`
- `results/full_recording/tables/modeling_dataset_summary.csv`
- `results/full_recording/tables/sample_exclusion_summary.csv`
- `results/full_recording/tables/temporal_split.csv`
- `results/full_recording/tables/feature_definition.csv`
- `results/full_recording/tables/baseline_model_comparison.csv`
- `results/full_recording/metrics/forecast_metrics.csv`
- `results/full_recording/metrics/test_predictions.csv`
- `results/full_recording/metrics/forecast_run_manifest.json`
- `results/full_recording/figures/forecast_actual_vs_predicted.png`
- `results/full_recording/figures/forecast_error_distribution.png`

Batas klaim: metrik held-out berlaku untuk dataset dan periode observasi ini; target adalah power dalam Watt, bukan energy saving.

## RQ3 — Occupancy-ablation evidence

**Pertanyaan:** Apakah occupancy memberikan incremental predictive value untuk forecasting power 30 menit ke depan?

Evidence:

- `results/full_recording/tables/occupancy_ablation_feature_definition.csv`
- `results/full_recording/tables/fair_ablation_check.csv`
- `results/full_recording/tables/occupancy_ablation_comparison.csv`
- `results/full_recording/tables/occupancy_level_error.csv`
- `results/full_recording/metrics/occupancy_ablation_metrics.csv`
- `results/full_recording/metrics/occupancy_ablation_bootstrap.csv`
- `results/full_recording/metrics/occupancy_ablation_test_predictions.csv`
- `results/full_recording/metrics/occupancy_ablation_manifest.json`
- `results/full_recording/figures/occupancy_ablation_comparison.png`
- `results/full_recording/figures/occupancy_level_error.png`

Batas klaim: treatment mempunyai point estimate test yang lebih baik, tetapi bootstrap confidence interval untuk MAE improvement mencakup nol dan tidak mendukung klaim efek kausal.

## RQ4 — Decision-support evidence

**Pertanyaan:** Bagaimana current Twin State, occupancy, dan forecast diterjemahkan menjadi recommendation yang transparan?

Evidence:

- `configs/decision_support.yaml`
- `results/full_recording/tables/decision_support_scenarios.csv`
- `results/full_recording/tables/decision_support_rule_summary.csv`
- `results/full_recording/tables/decision_support_consistency.csv`
- `results/full_recording/metrics/decision_support_manifest.json`
- `results/full_recording/figures/decision_support_rule_frequency.png`
- `results/full_recording/figures/decision_support_occupancy_distribution.png`
- `results/full_recording/figures/decision_support_forecast_delta.png`

Batas klaim: belum tersedia accept/reject manusia, post-recommendation outcome, causal evaluation, validated comfort threshold, atau autonomous control.

## Pemetaan bagian manuscript

| Bagian manuscript | Evidence repository |
| --- | --- |
| Introduction | Research questions dan literature review yang dikelola terpisah; tidak ada novelty claim dari repository |
| Methods | Architecture, provenance, canonical state, preprocessing, feature configuration, target, temporal split, model, dan metrik |
| Results | Tabel dan manifest resmi yang dipetakan ke RQ1–RQ4 di atas |
| Discussion | Keterbatasan teknis serta perbandingan literatur yang dilakukan terpisah |
| Conclusion | Hanya kesimpulan yang didukung held-out results dan limitation terdokumentasi |

Gunakan `paper/figures/` dan `paper/tables/` hanya untuk salinan terpilih atau link yang berasal dari `results/full_recording/`. Jangan mengetik ulang angka ilmiah secara manual ke manuscript.
