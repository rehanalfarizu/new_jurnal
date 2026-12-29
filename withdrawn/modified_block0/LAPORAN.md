# Laporan Eksperimen 4 Hari

## Ringkasan Hasil

1. **Dataset replay terverifikasi:** File `data/raw/sensor_data.csv` berisi 22 blok identik dari 92.160 baris. Total 2.027.520 = 22 × 92.160.

2. **Model Ridge tidak dapat generalisasi:** Pada data unik 4 hari, R² test negatif untuk semua model Ridge (control: -1.31, treatment: -1.14, historical: -1.09). Model lebih buruk dari mean baseline.

3. **Persistence relatif stabil:** MAE persistence naik dari 1.18 W ke 1.26 W (+0.08 W). Baseline sederhana tidak terlalu terpengaruh replay.

4. **Occupancy improvement lebih besar:** Improvement MAE dari 0.01 W (0.99%) ke 0.11 W (4.09%). Namun ini mungkin artefak dari perubahan alpha treatment.

5. **Bootstrap CI berubah signifikan:** Dengan block size yang dapat digunakan (30-240), CI tidak mencakup nol. Berbeda dengan hasil lama yang mencakup nol.

6. **Alpha treatment berubah:** Dari 10.0 (22 blok) ke 0.1 (4 hari). Ini menunjukkan regularisasi berbeda pada data yang berbeda.

7. **Decision support berubah:** Active recommendations naik dari 23.82% ke 38.95%. DS-RULE-001/002 tidak terpicu pada test 4 hari.

8. **Canonical state sama:** 100% success rate di kedua skenario.

9. **Sampel hilang:** 356 sampel dari 5.832 minute bins tidak dapat digunakan karena lag/rolling window 30 menit.

10. **Train/val/test:** 3,993 / 700 / 783 sampel (vs ~85,189 / 18,254 / 18,255 pada 22 blok).

## Angka yang Berubah Besar

| Metrik | Lama | Baru | Interpretasi |
|--------|------|------|--------------|
| Test R² (semua Ridge) | 0.63-0.66 | -1.09 to -1.31 | Model tidak generalisasi |
| MAE improvement (W) | 0.0107 | 0.1117 | 10× lebih besar |
| Treatment alpha | 10.0 | 0.1 | Regularisasi berbeda |
| Active recommendations % | 23.82% | 38.95% | +63% relatif |

## Angka yang Tetap Sama

| Metrik | Lama | Baru |
|--------|------|------|
| Canonical success rate | 100% | 100% |
| Control alpha | 0.1 | 0.1 |
| Persistence MAE (relatif) | ~1.18 W | ~1.26 W |

## Apakah Jawaban RQ2/RQ3 Berubah?

### RQ2: Apakah occupancy memberikan nilai prediktif inkremental?

**Lama:** Tidak signifikan (CI mencakup nol: [-0.0062, 0.0216] W).

**Baru:** Mungkin signifikan (CI tidak mencakup nol pada semua block size yang dapat digunakan). Namun:
- Block size asli (1,440) tidak dapat digunakan karena test samples (783) < block size
- Hasil dengan block size pengganti (30-240) perlu diinterpretasi dengan hati-hati
- R² negatif menunjukkan kedua model tidak valid pada data unik

**Kesimpulan:** Tidak dapat menarik kesimpulan RQ2 yang kuat dari data 4 hari karena model tidak generalisasi.

### RQ3: Apakah decision support dapat memberikan rekomendasi?

**Lama:** 23.82% active recommendations, DS-RULE-003 dominan (97.92%).

**Baru:** 38.95% active recommendations, DS-RULE-003 100%. DS-RULE-001/002 tidak terpicu.

**Kesimpulan:** Decision support tetap dapat memberikan rekomendasi, dengan distribusi rule yang berbeda.

## Kendala dan Pengaturan Pengganti

### Bootstrap Block Size

- **Masalah:** Block size asli (1,440 sampel = 24 jam) > test samples (783)
- **Perilaku kode:** `occupancy_ablation.py:67` secara diam-diam memotong block size ke panjang test set
- **Dampak:** CI runtuh ke satu titik (lower = upper = observed)
- **Pengaturan pengganti:** Analisis sensitivitas dengan block size 30, 60, 120, 240 sampel
- **Hasil:** Semua block size menghasilkan CI yang tidak mencakup nol

### Keterbatasan Lain

- Tidak ada perubahan pada `src/` yang diperlukan
- Semua CLI menerima path kustom sebagai argumen

## Keterbatasan Data

1. **Hanya ~4 hari data unik:** Tidak cukup untuk evaluasi model yang robust. Split 70/15/15 menghasilkan test ~14 jam saja.

2. **CSV dideskripsikan sebagai hasil transformasi:** Per `jurnal_penelitian/docs/METHODOLOGY.md`, skrip transformasi tidak tersedia.

3. **Tidak ada nilai 0 W:** Firmware menulis 0 ketika arus < 0.1 A, tapi minimum power dalam data adalah 25.4 W.

4. **Daya = V × I (daya semu):** Tanpa faktor daya, kWh, atau frekuensi. Lihat `review_round2/REVIEW_FACTS.md` untuk detail.

5. **Label kamera "Ruang Server":** Lokasi fisik perlu dikonfirmasi.

6. **Occupancy counting uncertainty:** Versi detector dan cadence aktual belum terverifikasi.

## Cara Mereproduksi

### Versi

```
Python: 3.11
pandas: 2.3.3
numpy: 2.3.5
matplotlib: 3.10.8
scikit-learn: 1.6.1
```

### Perintah

```bash
cd ~/Documents/new_jurnal

# 1. Siapkan data blok 0
head -n 92161 data/raw/sensor_data.csv > eksperimen_4hari/data/sensor_data_block0.csv

# 2. Jalankan pipeline
export MPLCONFIGDIR="${TMPDIR}/mpl"

python3 -m src.preprocessing.cli --config eksperimen_4hari/configs/experiment.yaml \
  explore --input eksperimen_4hari/data/sensor_data_block0.csv \
  --output-dir eksperimen_4hari/results/tables

python3 -m src.forecasting.cli \
  --input eksperimen_4hari/data/sensor_data_block0.csv \
  --config eksperimen_4hari/configs/experiment.yaml \
  --features-config eksperimen_4hari/configs/features.yaml \
  --processed-output eksperimen_4hari/results/processed/modeling_1min.csv \
  --tables-dir eksperimen_4hari/results/tables \
  --metrics-dir eksperimen_4hari/results/metrics \
  --figures-dir eksperimen_4hari/results/figures

python3 -m src.forecasting.occupancy_cli \
  --input eksperimen_4hari/data/sensor_data_block0.csv \
  --config eksperimen_4hari/configs/experiment.yaml \
  --features-config eksperimen_4hari/configs/features.yaml \
  --processed-output eksperimen_4hari/results/processed/modeling_1min.csv \
  --tables-dir eksperimen_4hari/results/tables \
  --metrics-dir eksperimen_4hari/results/metrics \
  --figures-dir eksperimen_4hari/results/figures

python3 -m src.twin_state.cli \
  --input eksperimen_4hari/data/sensor_data_block0.csv \
  --config eksperimen_4hari/configs/experiment.yaml \
  --tables-dir eksperimen_4hari/results/tables \
  --metrics-dir eksperimen_4hari/results/metrics

python3 -m src.decision_support.cli \
  --predictions eksperimen_4hari/results/metrics/occupancy_ablation_test_predictions.csv \
  --modeling-state eksperimen_4hari/results/processed/modeling_1min.csv \
  --experiment-config eksperimen_4hari/configs/experiment.yaml \
  --decision-config eksperimen_4hari/configs/decision_support.yaml \
  --device-summary eksperimen_4hari/results/tables/device_summary.csv \
  --stage4-manifest eksperimen_4hari/results/metrics/occupancy_ablation_manifest.json \
  --stage5-manifest eksperimen_4hari/results/metrics/canonical_state_evaluation_manifest.json \
  --tables-dir eksperimen_4hari/results/tables \
  --metrics-dir eksperimen_4hari/results/metrics \
  --figures-dir eksperimen_4hari/results/figures

# 3. Bootstrap sensitivity
python3 eksperimen_4hari/scripts/bootstrap_sensitivity.py

# 4. Hourly profile dan figures
python3 eksperimen_4hari/scripts/build_profile_figures.py
```

## Pertanyaan untuk Penulis

1. Apakah ada data tambahan (non-replay) yang dapat digunakan untuk validasi?

2. Mengapa R² negatif pada data unik? Apakah ini menunjukkan overfitting pada pola replay?

3. Bagaimana seharusnya bootstrap CI diinterpretasi ketika block size asli tidak dapat digunakan?

4. Apakah perubahan alpha treatment (10.0 → 0.1) mempengaruhi interpretasi occupancy improvement?

5. Apakah hasil decision support dengan 783 sampel test cukup representatif?
