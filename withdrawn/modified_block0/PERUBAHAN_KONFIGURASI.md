# Perubahan Konfigurasi

Konfigurasi disalin dari `configs/` ke `eksperimen_4hari/configs/` tanpa mengubah file asli.

## Perubahan di `eksperimen_4hari/configs/experiment.yaml`

| Kunci | Nilai Lama | Nilai Baru |
|-------|-----------|-----------|
| `data.raw_path` | `data/raw/sensor_data.csv` | `eksperimen_4hari/data/sensor_data_block0.csv` |

## Perubahan di `eksperimen_4hari/configs/decision_support.yaml`

| Kunci | Nilai Lama | Nilai Baru |
|-------|-----------|-----------|
| `input.room_id_source` | `configs/experiment.yaml` | `eksperimen_4hari/configs/experiment.yaml` |
| `input.device_id_source` | `results/tables/device_summary.csv` | `eksperimen_4hari/results/tables/device_summary.csv` |

**Catatan:** Kedua kunci `room_id_source` dan `device_id_source` hanya metadata dokumentasi. Kode di `src/decision_support/` tidak membaca kunci ini (diverifikasi dengan grep).

## File yang Tidak Diubah

| File | Alasan |
|------|--------|
| `eksperimen_4hari/configs/features.yaml` | Tidak ada path yang perlu diubah. Daftar fitur sama persis. |

## Pengaturan Ilmiah yang Dipertahankan

Semua pengaturan berikut tetap sama dengan eksperimen asli:

- Target: `power(t+30 min)` dalam W
- Daftar fitur: 16 non-occupancy + 11 occupancy = 20 control / 31 treatment
- Grid alpha Ridge: `[0.1, 1.0, 10.0, 100.0]`
- Pemilihan model: `validation_mae` (minimum)
- Split kronologis: 70% train / 15% validation / 15% test
- Scaler: fit pada train only
- Timezone: UTC
- Random seed: 42
