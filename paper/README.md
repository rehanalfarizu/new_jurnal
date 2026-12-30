# Bahan naskah: gambar, tabel, dan peta bukti

Folder ini berisi semua gambar dan tabel naskah revisi final JISI (ID 2027). Semuanya dibuat oleh [`scripts/make_paper_figures_tables.py`](../scripts/make_paper_figures_tables.py) dari isi [`results/`](../results/README.md). Tidak ada angka yang diketik tangan.

Untuk mengedit naskah dengan Claude di Word, ikuti [`PANDUAN_CLAUDE_WORD.md`](PANDUAN_CLAUDE_WORD.md). File itu berisi angka final, caption, dan daftar periksa per poin editor.

Hasil replay yang sudah ditarik tidak boleh dikutip. Lihat [`withdrawn/`](../withdrawn/README.md).

## Cara membuat ulang

```bash
MPLCONFIGDIR=$TMPDIR/mpl .venv/bin/python -m scripts.make_paper_figures_tables
```

Langkah ini juga dijalankan di akhir [`scripts/run_primary_pipeline.sh`](../scripts/run_primary_pipeline.sh). Figure 1, Figure 6, Table 1 dan Table 2(b) membaca file privat (`data/source/` dan `results/*/processed/`), sehingga hanya bisa dibuat ulang dengan akses ke workbook. Gambar dan tabel lainnya hanya membaca file publik di `results/`.

## Gambar (`figures/`, PNG 300 dpi)

| Naskah | File | Isi | Sumber |
| --- | --- | --- | --- |
| Figure 1 | `fig1_recording_overview.png` | Rekaman lengkap: daya, suhu, kelembapan, occupancy; periode kamera mati diarsir | `processed/modeling_1min.csv` (privat) |
| Figure 2 | `fig2_workflow.png` | Alur metode, termasuk langkah persiapan data 1–3 (hitam putih) | teks di skrip |
| Figure 3 | `fig3_observed_vs_predicted.png` | Observasi vs prediksi pada data uji: (a) rekaman penuh, (b) periode kamera aktif | `metrics/test_predictions.csv` |
| Figure 4 | `fig4_residuals.png` | Residual per model | `metrics/test_predictions.csv` |
| Figure 5 | `fig5_ridge_vs_persistence.png` | Selisih MAE Ridge − persistence, 95% CI, blok 30/60/120 | `metrics/bootstrap_persistence_comparison.csv` |
| Figure 6 | `fig6_occupancy_by_split.png` | Occupancy per split: alasan ablation tidak dapat diuji | `processed/modeling_1min.csv` (privat), `tables/temporal_split.csv` |
| Figure 7 | `fig7_rule_frequency.png` | Frekuensi rule pada data uji | `tables/decision_support_rule_summary.csv` |
| Figure 8 (a) | `fig8a_outcomes_by_occupancy.png` | Hasil rule per jumlah orang | `tables/decision_support_scenarios.csv` |
| Figure 8 (b) | `fig8b_forecast_delta_by_rule.png` | Perubahan forecast per rule (boxplot dengan median) | `tables/decision_support_scenarios.csv` |

## Tabel (`tables/`, CSV dan [`tables.md`](tables/tables.md))

| Naskah | File | Isi |
| --- | --- | --- |
| Table 1 (a) | `table1a_dataset.csv` | Karakteristik rekaman, SHA-256 workbook |
| Table 1 (b) | `table1b_variables.csv` | Statistik deskriptif per kolom |
| Table 2 (a) | `table2a_preparation.csv` | Langkah persiapan: aturan, alasan, jumlah record |
| Table 2 (b) | `table2b_first_rows.csv` | Lima baris pertama workbook, apa adanya |
| Table 3 | `table3_split.csv` | Split kronologis, kedua analisis |
| Table 4 | `table4_canonical.csv` | Evaluasi canonical twin state |
| Table 5 | `table5_forecasting.csv` | MAE, RMSE, R², dan ΔMAE vs persistence dengan 95% CI |
| Table 6 | `table6_decision_support.csv` | Frekuensi rule, kedua analisis |

## Peta klaim dan bukti

| Klaim di naskah | Bukti | Batas klaim |
| --- | --- | --- |
| Data primer adalah workbook asli yang tidak diubah | `results/full_recording/metrics/workbook_conversion_audit.json`, `test_message_audit.json`, [`docs/data_preparation.md`](../docs/data_preparation.md) | 0 nilai diubah; 2 pesan uji manual dikeluarkan; occupancy hanya dikosongkan untuk analisis periode kamera aktif |
| Kesimpulan tidak bergantung pada pesan uji | `results/sensitivity_with_test_messages/` | Uji sensitivitas, bukan hasil utama |
| Canonical twin state konsisten | `results/full_recording/tables/canonical_state_evaluation.csv`, `metrics/canonical_state_evaluation_manifest.json` | Tidak membuktikan latensi fisik-ke-digital atau sinkronisasi kamera-sensor |
| Persistence adalah baseline terkuat | `metrics/forecast_metrics.csv`, `metrics/bootstrap_persistence_comparison.csv` | Rekaman penuh: semua interval di atas nol. Periode kamera aktif: interval blok 30 dan 60 menit mencakup nol; blok 120 menit di atas nol, tetapi hanya dari 2 blok |
| Kontribusi occupancy terhadap forecasting tidak dapat diuji | `metrics/occupancy_ablation_metrics.csv`, `tables/occupancy_level_error.csv`, Figure 6 | Occupancy konstan di data latih (0 di rekaman penuh, 3 di periode kamera aktif), sehingga treatment = control |
| Occupancy dipakai dalam decision support | `tables/decision_support_rule_summary.csv`, `metrics/decision_support_manifest.json` | Belum ada umpan balik pengguna, outcome setelah rekomendasi, atau threshold kenyamanan tervalidasi |

Semua path di atas relatif terhadap `results/full_recording/` kecuali disebut lain. File yang sama ada juga di `results/camera_active_period/`.
