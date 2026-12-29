# Panduan mengedit naskah dengan Claude di Word

Panduan ini untuk revisi final JISI ID 2027. Claude di Word tidak bisa melihat repo ini, jadi semua angka dan aturan yang ia butuhkan ada di sini.

**Cara pakai:** salin blok **"Konteks untuk Claude di Word"** di bawah ke chat Claude di Word sekali di awal. Lalu kerjakan naskah per bagian mengikuti daftar periksa. Di setiap bagian, minta Claude di Word memakai angka dari blok konteks saja.

Semua angka di sini berasal dari `results/` dan `paper/tables/` (commit di branch `main`). Kalau pipeline dijalankan ulang dan angkanya berubah, perbarui file ini dulu.

---

## Konteks untuk Claude di Word (salin seluruh blok ini)

```text
You are helping revise JISI manuscript ID 2027 for its final revision. Use ONLY the facts
and numbers below. Do not invent, round differently, or reuse any number from the current
manuscript text: the numbers currently in the manuscript come from withdrawn analyses.

NEW TITLE (final):
A Canonical-State Digital Twin Framework for Occupancy-Aware Smart-Room Decision Support
and Power Forecasting

DATA (primary, the only data used for results)
- Source: Azure export workbook, one gateway (RASPBERRY_PI_GATEWAY_001), one monitored
  outlet, residential living room.
- Workbook SHA-256: dd8b5028eda7bca0265da4ada881e1ed1f1ec84afb6b6f0a33cd82f9984f4d29
- 92,160 records x 8 columns; 2026-05-19 17:10 to 2026-05-23 18:22 UTC (4.05 days);
  median sampling interval 3.53 s; 8 gaps > 60 s (longest 29.1 min).
- The first workbook row has power 484 W (current 2.2 A); the next rows are V = I = P = 0.
  It is kept as recorded and only lies off the scale of Figure 1.
- Zero electrical values are kept as recorded (2,812 zero power values): the firmware sets
  power to 0 below 0.1 A or when a sensor is disconnected.

DATA PREPARATION (every step; nothing generated)
- Step 1: workbook -> CSV, every cell's text copied verbatim (scripts/xlsx_to_csv.py).
  0 values changed, 92,160 rows in and out. CSV SHA-256
  e497d6dd0683c66fb50bb7766533ed197e1cd5f5ce8179061257431bef0676d1.
- Step 2 (camera-active analysis only): the Raspberry Pi camera was not running before
  the first non-zero occupancy reading, 2026-05-22 17:11:19 UTC. The cloud ingestion
  code stored absent camera data as 0, so those zeros mean "no camera data". Rule: rows
  before the first non-zero occupancy reading are camera-inactive; their occupancy is set
  to missing (scripts/mask_camera_inactive.py). 67,351 values affected (67,349 zeros,
  2 already empty); 0 values generated; other columns unchanged.
  From the cut-off: 24,809 rows (about 25 h), occupancy 3 (21,613), 5 (3,195), 1 (1).
- The full-recording analysis uses the Step 1 file. Its test period (23 May 03:47-18:22
  UTC) lies entirely after the camera cut-off.

METHOD
- One-minute UTC grid (empty bins stay missing), non-future features, target = power at
  t + 30 min, chronological split 70/15/15.
- Models: persistence; Ridge on power history only; Ridge without occupancy (non-occupancy
  multivariate); Ridge with occupancy (ablation treatment, same features + occupancy).
- Model selection by validation MAE selected persistence.
- Uncertainty: moving-block bootstrap of MAE(Ridge) - MAE(persistence) on the test set,
  1,000 iterations, 95% interval, blocks of 30, 60 and 120 samples (1 sample = 1 minute).

SPLITS (usable samples train / validation / test)
- Full recording: 3,932 / 701 / 784 (test 23 May 03:47-18:22 UTC).
- Camera-active period: 964 / 196 / 136 (test 23 May 14:35-18:22 UTC).

CANONICAL TWIN STATE (full recording)
- 92,160 / 92,160 records transformed and schema-conforming; 92,160 valid timestamps.
- 0 value-preservation mismatches in 737,278 non-null telemetry cells (8 fields).
- 2 records carry a quality flag (missing occupancy); empty cells become null, not 0.
- 0 duplicate timestamps; 0 determinism failures in 11 re-checked records.

FORECASTING, TEST SET (MAE W / RMSE W / R2)
Full recording (n = 784):
- Persistence 1.255 / 1.695 / 0.312
- Ridge, power history only 2.555 / 2.997 / -1.153
- Ridge, non-occupancy 1.955 / 2.399 / -0.380
- Ridge, with occupancy 1.955 / 2.399 / -0.380
Camera-active period (n = 136):
- Persistence 0.958 / 1.227 / 0.176
- Ridge, power history only 1.036 / 1.270 / 0.117
- Ridge, non-occupancy 1.086 / 1.370 / -0.027
- Ridge, with occupancy 1.086 / 1.370 / -0.027

MAE(Ridge) - MAE(persistence), W, 95% CI for blocks 30 / 60 / 120
Full recording (27 / 14 / 7 blocks):
- Ridge, power history only +1.300: [0.850, 1.902] / [0.761, 2.126] / [0.672, 2.355]
- Ridge, non-occupancy (= with occupancy) +0.700: [0.338, 1.162] / [0.322, 1.277] / [0.277, 1.429]
Camera-active period (5 / 3 / 2 blocks):
- Ridge, power history only +0.078: [-0.569, 0.502] / [-0.519, 0.360] / [-0.031, 0.208]
- Ridge, non-occupancy (= with occupancy) +0.128: [-0.628, 0.649] / [-0.565, 0.521] / [-0.051, 0.229]
Interpretation: on the full recording persistence is more accurate than every Ridge
model (all intervals above zero). In the camera-active period no Ridge model can be
distinguished from persistence (all intervals include zero); the 120-sample result rests
on two blocks only and is not more precise.

OCCUPANCY ABLATION
- Treatment equals control to within 1e-13 W in both analyses, because occupancy is
  constant in the training data (0 = camera not running, in the full recording; 3 in the
  camera-active period). Occupancy 5 appears only in the test period.
- Conclusion: the contribution of occupancy to power forecasting could NOT be tested on
  this recording. Do not claim that occupancy improves, or does not improve, forecasts.

DECISION SUPPORT, TEST SET (rules DS-RULE-000 ... DS-RULE-004)
- Full recording (n = 784): DS-RULE-003 (occupancy > 0 and temperature > 32 C or
  humidity > 75%) 304 (38.8%); DS-RULE-004 (normal monitoring) 480 (61.2%);
  DS-RULE-000, -001, -002: 0. No active recommendation depended on the forecast.
  Test occupancy: 3 persons in 698 samples, 5 persons in 86.
- Camera-active period (n = 136): DS-RULE-002 (forecast - current power > 2 W, uses the
  forecast) 8 (5.9%); DS-RULE-004 128 (94.1%).
- Occupancy is used by DS-RULE-001 and DS-RULE-003.
- Not evaluated: user accept/reject, outcomes after recommendations, validated comfort
  thresholds, autonomous control.

WITHDRAWN (must not appear as results)
- The earlier CSV prepared by a collaborator: timestamps shifted by 84 days 17:56:12,
  79,280 of 92,160 occupancy values changed (16,580 of them non-zero in the workbook),
  zero electrical values replaced. The tool and rules used are not available.
- The 22x replay (2,027,520 rows, 89.09 days) and every result from it: forecasting,
  ablation, bootstrap, decision support, Figures 3-8 of the previous version.
- Old numbers that must not survive anywhere: 783 test samples, 4.09%, 305 recommendations,
  2,027,520, 89.09 days, 18,126 held-out samples, bootstrap block 1,440.

STYLE RULES
- Report each result once, primary data first (full recording, then camera-active period).
- "Occupancy-aware" qualifies decision support and the canonical state, never forecasting
  accuracy.
- Persistence is the reference for every model.
```

---

## Daftar periksa per bagian naskah

Centang setiap baris setelah dikerjakan di Word. Kolom "Poin" merujuk ke nomor poin di email editor.

### Judul, abstrak, kata kunci

- [ ] **(6)** Ganti judul dengan judul baru di blok konteks.
- [ ] **(2, 4, 6)** Tulis ulang abstrak. Hapus seluruh kalimat lama berikut:
  - "dataset derived from the field recording ... Its preparation could not be fully reconstructed"
  - "A replay of the same block was used to test transformation at higher volume ..."
  - "Across 783 test samples ... reduced the mean absolute error of Ridge by 4.09%"
  - "Of the 783 samples, 305 produced traceable active recommendations"
- [ ] **(6)** Isi abstrak baru: workbook asli 92.160 record; canonical 0 mismatch; persistence paling akurat (1,255 vs 1,955 W, CI di atas nol); kontribusi occupancy tidak dapat diuji; 304 rekomendasi DS-RULE-003 yang memakai occupancy.
- [ ] **(6)** Bagian *Novelty/Value* tidak lagi menjanjikan "test whether occupancy adds predictive value" sebagai hasil.

### Pendahuluan

- [ ] **(6)** Paragraf kontribusi di akhir Pendahuluan: occupancy dipakai di decision support dan canonical state; forecasting dibandingkan dengan persistence.
- [ ] Pertanyaan penelitian tentang occupancy dijawab jujur: "could not be tested on this recording".

### Metode 2.1: data dan etika

- [ ] **(1)** Pernyataan etik dan ringkasan consent penghuni. Tulis tanggal surat apa adanya; jangan menyebutnya persetujuan sebelumnya kalau surat terbit setelah perekaman.
- [ ] **(2)** Ganti "as they appear in the evaluated CSV" dengan "as they appear in the source workbook".
- [ ] **(2)** Sebut SHA-256 workbook dan tawarkan akses rahasia ke editor.
- [ ] **(3)** Tulis langkah persiapan 1 dan 2 dengan aturan, alasan, dan jumlah record (67.351 dikosongkan, 0 dibuat).
- [ ] **(3)** Jelaskan bahwa analisis rekaman penuh memakai file langkah 1, dan langkah 2 hanya untuk analisis periode kamera aktif.
- [ ] Sebut baris pertama 484 W dan nilai nol listrik yang dipertahankan.
- [ ] **Table 1** diganti dengan `table1a_dataset` (a) dan `table1b_variables` (b).
- [ ] **Table 2** diganti dengan `table2a_preparation` (a) dan `table2b_first_rows` (b).
- [ ] **Figure 1** diganti dengan `fig1_recording_overview.png`.

### Metode 2.2–2.4: split, model, evaluasi

- [ ] **Table 3** diganti dengan `table3_split`.
- [ ] **(3)** **Figure 2** diganti dengan `fig2_workflow.png` (memuat langkah persiapan 1 dan 2).
- [ ] **(6)** Jelaskan bootstrap: blok 30, 60, 120 sampel, 1.000 iterasi, perbandingan setiap Ridge dengan persistence.
- [ ] **(4)** Hapus deskripsi replay 22× dari metode. Kalau tetap ingin disebut, cukup satu kalimat bahwa replay ditarik (lihat cover letter).
- [ ] **(4)** Perbaiki klaim leakage: replay mengulang blok yang sama, jadi data uji memuat pengukuran yang juga ada di data latih.

### Hasil dan diskusi

- [ ] **(10)** Urutan: canonical state → forecasting vs persistence → ablation → decision support. Setiap hasil sekali saja, rekaman penuh dulu.
- [ ] **Table 4** diganti dengan `table4_canonical`.
- [ ] **Table 5** diganti dengan `table5_forecasting`.
- [ ] **(4)** **Figure 3**: hapus kedua gambar lama, ganti dengan satu `fig3_observed_vs_predicted.png`.
- [ ] **Figure 4** diganti dengan `fig4_residuals.png`.
- [ ] **(6)** **Figure 5** diganti dengan `fig5_ridge_vs_persistence.png`.
- [ ] **Figure 6** diganti dengan `fig6_occupancy_by_split.png`. Paragrafnya sekarang menjelaskan kenapa ablation tidak dapat diuji, bukan MAE per jumlah orang.
- [ ] **Table 6** diganti dengan `table6_decision_support`.
- [ ] **Figure 7** diganti dengan `fig7_rule_frequency.png`. Hapus "18,126 held-out samples" dari caption.
- [ ] **(9)** **Figure 8** diganti dengan `fig8a_outcomes_by_occupancy.png` (a) dan `fig8b_forecast_delta_by_rule.png` (b), resolusi asli 300 dpi. Saat menyisipkan, jangan biarkan Word mengompres gambar (File → Opsi → Tingkat Lanjut → "Jangan kompres gambar dalam file").
- [ ] Diskusi: persistence sebagai baseline terkuat; occupancy tidak dapat diuji karena kamera aktif sekitar 25 jam dan occupancy konstan di data latih; ini justru menunjukkan pentingnya pembedaan missing vs zero.

### Kesimpulan, pernyataan AI, referensi

- [ ] **(6)** Kesimpulan sama pesannya dengan judul dan abstrak.
- [ ] **(8)** Pernyataan AI: ChatGPT, Claude (Claude Code untuk analisis dan kode, Claude di Word untuk penyuntingan), masing-masing dengan kegunaan dan versinya.
- [ ] **(7)** Pernyataan ketersediaan data dan kode: URL repo, tag `experiment-v2.0-source-workbook`, akses rahasia workbook.

### Pemeriksaan akhir di Word

- [ ] Cari (Cmd+F) setiap angka lama: `783`, `4.09`, `305`, `2,027,520`, `89.09`, `18,126`, `1,440`, `replay`, `evaluated CSV`. Hasilnya harus kosong, kecuali `replay` di kalimat yang menyatakan replay ditarik.
- [ ] Cari judul lama ("Power Forecasting and Decision Support") di header halaman dan metadata.
- [ ] Setiap angka di abstrak, teks, tabel, dan gambar sama dengan blok konteks.

---

## Caption gambar dan tabel

| Item | Caption (bahasa Inggris) |
| --- | --- |
| Table 1 | Characteristics of the source workbook: (a) recording; (b) recorded variables. |
| Table 2 | Data preparation: (a) every step with its rule, reason and affected records; (b) the first five rows as they appear in the source workbook. |
| Table 3 | Chronological split of the full recording and the camera-active period. |
| Table 4 | Evaluation of the canonical twin state on the full recording. |
| Table 5 | Test-set forecasting accuracy and MAE difference from persistence (95% moving-block bootstrap interval, 30-minute blocks). |
| Table 6 | Decision-support rules triggered on the test sets. |
| Figure 1 | The full recording: power proxy, temperature, humidity and occupancy; the shaded span marks the period before the camera was running. |
| Figure 2 | Research workflow, including the two data-preparation steps. |
| Figure 3 | Observed and predicted power on the test set: (a) full recording; (b) camera-active period. |
| Figure 4 | Test-set residuals of each model. |
| Figure 5 | MAE difference of each Ridge model from persistence with 95% moving-block bootstrap intervals for 30-, 60- and 120-minute blocks. |
| Figure 6 | Recorded occupancy across the training, validation and test periods: (a) full recording; (b) camera-active period. |
| Figure 7 | Frequency of each decision-support rule on the test sets: (a) full recording; (b) camera-active period. |
| Figure 8 | Rule outcomes on the full-recording test set: (a) by recorded occupancy; (b) forecast change by emitted rule. |

---

## Bahan cover letter (poin yang berasal dari repo)

| Poin | Bukti yang dirujuk |
| --- | --- |
| 2 | `results/full_recording/`, `results/camera_active_period/` |
| 3 | `docs/data_preparation.md`, `scripts/xlsx_to_csv.py`, `scripts/mask_camera_inactive.py`, `metrics/camera_mask_audit.json` |
| 4, 5 | `withdrawn/README.md`, `withdrawn/modified_block0/workbook_comparison.csv` |
| 6 | `metrics/bootstrap_persistence_comparison.csv` |
| 7 | `docs/data_provenance.md`, tag `experiment-v2.0-source-workbook` (dibuat setelah push) |
| 9 | `paper/figures/fig8b_forecast_delta_by_rule.png` (300 dpi) |
