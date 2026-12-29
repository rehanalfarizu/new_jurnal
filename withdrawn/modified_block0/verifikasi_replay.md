# Verifikasi Replay Dataset

## Ringkasan

File `data/raw/sensor_data.csv` berisi **22 blok identik** dari 92.160 baris.
Total baris: 2.027.520 = 22 × 92.160.

## Hash File Asli

```
SHA-256: ca7831a188a191edbf82a673fac90dbb875b5095986ed07699c02530f2a02a0e
Jumlah baris: 2.027.521 (termasuk header)
```

## Rentang Waktu Blok 0

- **Mulai:** 2026-02-23 23:14:43.896301 UTC
- **Selesai:** 2026-02-28 00:25:55.205498 UTC
- **Durasi:** ~4 hari 1 jam 11 menit

## Offset Antar Blok

Setiap blok ke-k digeser sebesar k × 4 hari 01:11:14.834389 (±1 μs) dari blok 0.

| Blok | Offset dari Blok 0 |
|------|-------------------|
| 0 | 0 |
| 1 | 4d 01:11:14.834389 |
| 2 | 8d 02:22:29.668778 |
| ... | ... |
| 21 | 84d 23:38:11.521569 |

## Verifikasi Identitas Nilai

Semua 22 blok identik pada keenam kolom nilai:
- Suhu (°C)
- Kelembaban (%)
- Tegangan (V)
- Arus (A)
- Daya (W)
- Jumlah Orang

Verifikasi dilakukan dengan membandingkan hash nilai setiap blok. Semua blok menghasilkan hash identik.

## File Blok 0

```
Path: eksperimen_4hari/data/sensor_data_block0.csv
Jumlah baris: 92.161 (termasuk header)
SHA-256: 4a8dca3461fbc3cd7a75c3a4a9b8da1bab65ceb6de4e443fbde79751ed56c182
```

### Verifikasi Identitas dengan File Asli

```bash
head -n 92161 data/raw/sensor_data.csv | cmp - eksperimen_4hari/data/sensor_data_block0.csv
# Hasil: file identik (tidak ada output)
```

## Implikasi

Karena data 22 blok adalah salinan berulang, evaluasi pada data penuh tidak benar-benar out-of-sample. Partisi uji berisi pola yang sama dengan partisi latih. Eksperimen 4 hari ini menggunakan hanya blok 0 untuk evaluasi yang lebih valid.
