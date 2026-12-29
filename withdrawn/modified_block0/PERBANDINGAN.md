# Perbandingan Hasil: 22 Blok Replay vs 4 Hari Unik

## Ringkasan

| Aspek | 22 Blok (Lama) | 4 Hari (Baru) | Perubahan |
|-------|---------------|---------------|-----------|
| Jumlah rekaman mentah | 2,027,520 | 92,160 | -95.5% |
| Durasi (hari) | ~88 | ~4 | -95.5% |
| Minute bins | 128,289 | 5,832 | -95.5% |
| Sampel usable | 121,698 | 5,476 | -95.5% |

## Pembagian Train/Val/Test

| Split | 22 Blok | 4 Hari |
|-------|---------|--------|
| Train | ~85,189 | 3,993 |
| Validation | ~18,254 | 700 |
| Test | ~18,255 | 783 |

**Sumber lama:** `results/metrics/occupancy_ablation_manifest.json` (common_usable_samples: 121,698)

## Metrik Forecasting (Test Set)

### Persistence Baseline

| Metrik | 22 Blok | 4 Hari | Selisih |
|--------|---------|--------|---------|
| MAE (W) | 1.176 | 1.256 | +0.080 |
| RMSE (W) | 1.729 | 1.692 | -0.037 |
| R² | 0.598 | 0.316 | -0.282 |

### Historical Power Ridge

| Metrik | 22 Blok | 4 Hari | Selisih |
|--------|---------|--------|---------|
| MAE (W) | 1.124 | 2.578 | +1.454 |
| RMSE (W) | 1.649 | 2.955 | +1.306 |
| R² | 0.635 | -1.089 | -1.724 |

### Non-Occupancy Ridge (Control)

| Metrik | 22 Blok | 4 Hari | Selisih |
|--------|---------|--------|---------|
| MAE (W) | 1.080 | 2.732 | +1.652 |
| RMSE (W) | 1.621 | 3.104 | +1.483 |
| R² | 0.647 | -1.305 | -1.952 |

### Occupancy Ridge (Treatment)

| Metrik | 22 Blok | 4 Hari | Selisih |
|--------|---------|--------|---------|
| MAE (W) | 1.069 | 2.621 | +1.552 |
| RMSE (W) | 1.601 | 2.995 | +1.394 |
| R² | 0.656 | -1.145 | -1.801 |

**Sumber lama:** `results/metrics/forecast_metrics.csv`, `results/metrics/occupancy_ablation_metrics.csv`

## Alpha Terpilih

| Model | 22 Blok | 4 Hari |
|-------|---------|--------|
| Control | 0.1 | 0.1 |
| Treatment | 10.0 | 0.1 |

**Catatan:** Treatment alpha berubah dari 10.0 ke 0.1 pada data 4 hari.

## Occupancy Ablation

| Metrik | 22 Blok | 4 Hari |
|--------|---------|--------|
| MAE improvement (W) | 0.0107 | 0.1117 |
| MAE improvement (%) | 0.99% | 4.09% |
| 95% CI lower (W) | -0.0062 | * |
| 95% CI upper (W) | 0.0216 | * |
| CI covers zero? | Ya | * |

*Bootstrap block 1,440 tidak dapat digunakan karena test samples (783) < block size. Lihat analisis sensitivitas di bawah.

### Analisis Sensitivitas Bootstrap (4 Hari)

| Block Size | Improvement (W) | 95% CI | Covers Zero? |
|------------|-----------------|--------|--------------|
| 30 | 0.1117 | [0.0876, 0.1343] | Tidak |
| 60 | 0.1117 | [0.0808, 0.1400] | Tidak |
| 120 | 0.1117 | [0.0812, 0.1502] | Tidak |
| 240 | 0.1117 | [0.0767, 0.1553] | Tidak |

**Catatan:** Dengan block size yang dapat digunakan, improvement konsisten signifikan (CI tidak mencakup nol).

**Sumber:** `eksperimen_4hari/results/metrics/bootstrap_sensitivity.csv`

## Canonical State Evaluation

| Metrik | 22 Blok | 4 Hari |
|--------|---------|--------|
| Total records | 2,027,520 | 92,160 |
| Success rate | 100% | 100% |
| Schema conformity | 100% | 100% |
| Value preservation | 100% | 100% |

**Sumber lama:** `results/metrics/canonical_state_evaluation_manifest.json`

## Decision Support

| Metrik | 22 Blok | 4 Hari |
|--------|---------|--------|
| Evaluated samples | 18,126 | 783 |
| Active recommendations | 4,318 | 305 |
| Active % | 23.82% | 38.95% |
| DS-RULE-000 | 0 | 0 |
| DS-RULE-001 | 45 | 0 |
| DS-RULE-002 | 45 | 0 |
| DS-RULE-003 | 4,228 | 305 |
| DS-RULE-004 | 13,808 | 478 |
| DS-RULE-003 share | 97.92% | 100% |

**Sumber lama:** `git show experiment-v1.0:results/metrics/decision_support_manifest.json`

## Interpretasi Utama

1. **Model Ridge lebih buruk pada data unik:** R² negatif menunjukkan model Ridge tidak dapat generalisasi. Pada data replay, pola test = pola train, sehingga R² tinggi palsu.

2. **Persistence relatif stabil:** MAE persistence hanya naik 0.08 W, menunjukkan baseline sederhana tidak terlalu bergantung pada replay.

3. **Occupancy improvement lebih besar:** Pada data unik, improvement 0.11 W (4.09%) vs 0.01 W (0.99%). Ini mungkin karena treatment alpha berubah.

4. **Bootstrap CI berubah:** Pada data unik dengan block size yang dapat digunakan, CI tidak mencakup nol. Berbeda dengan hasil lama.

5. **DS-RULE-001/002 tidak terpicu:** Tidak ada sampel dengan occupancy=0 & power>40W atau forecast delta>2W pada test set 4 hari.
