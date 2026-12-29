# Sumber dan penanganan data

## Dataset sumber

Satu rekaman lapangan asli dari rumah pribadi, diekspor dari Azure sebagai workbook. Workbook bersifat privat dan **tidak** disimpan di repository; editor dapat diberi akses rahasia untuk verifikasi.

| Properti | Nilai |
| --- | --- |
| Nama file | `sensor_data_export_2026-05-17_to_2026-05-23.xlsx` |
| SHA-256 | `dd8b5028eda7bca0265da4ada881e1ed1f1ec84afb6b6f0a33cd82f9984f4d29` |
| Record | 92.160 |
| Kolom | 8 (`Timestamp`, `DeviceID`, `Suhu (C)`, `Kelembaban (%)`, `Tegangan (V)`, `Arus (A)`, `Daya (W)`, `Jumlah Orang`) |
| Device unik | 1 (`RASPBERRY_PI_GATEWAY_001`) |
| Waktu awal | `2026-05-19T17:10:55.418478Z` |
| Waktu akhir | `2026-05-23T18:22:06.727676Z` |
| Kamera aktif sejak | `2026-05-22T17:11:19.038202Z` |

Definisi setiap kolom ada di [`data_dictionary.csv`](data_dictionary.csv). Profil lengkap (statistik deskriptif, missing, duplikasi, interval sampling, gap) dihitung ulang oleh pipeline dan disimpan di [`results/full_recording/tables/`](../results/full_recording/tables/).

## Lokasi lokal

```text
data/
├── README.md, data_dictionary.csv        dipublikasikan
└── source/                               privat, diabaikan Git
    ├── sensor_data_workbook.csv          konversi verbatim workbook
    ├── sensor_data_workbook_masked.csv   occupancy missing saat kamera mati
    └── sensor_data_camera_window.csv     baris sejak kamera aktif
```

Ketiga file dibuat oleh [`scripts/run_primary_pipeline.sh`](../scripts/run_primary_pipeline.sh). Langkah, aturan, alasan, dan jumlah record terdampak dijelaskan di [persiapan data](../docs/data_preparation.md). `data/raw/`, `data/interim/`, `data/processed/`, dan `data/source/` diabaikan Git; data gambar, kredensial, atau ekspor penuh tidak boleh dicatat ke repository.

## Penanganan timestamp

Timestamp workbook memiliki suffix `Z` (UTC) dan tujuh digit pecahan detik. Pipeline:

1. mempertahankan teks timestamp asli di CSV;
2. mem-parse nilai ke UTC dengan presisi mikrodetik;
3. menyimpan hasil canonical dengan suffix `Z`;
4. mencatat kegagalan parse bila ada (pada rekaman ini: 0); dan
5. tidak mengonversi nilai secara diam-diam ke zona `Asia/Jakarta`.

## Dataset modeling satu menit

Tahap 3 membuat `results/*/processed/modeling_1min.csv` tanpa menimpa CSV sumber. File memuat grid UTC satu menit yang lengkap dari waktu awal sampai akhir, termasuk bin tanpa telemetry sebagai missing, target `target_power_30m`, feature backward-looking, label split, indikator eligibility, dan alasan eksklusi. Tidak ada forward-fill atau interpolasi. File ini memuat seluruh rekaman per menit, sehingga tidak dipublikasikan.
