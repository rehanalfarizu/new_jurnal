# Canonical twin state yang executable

Canonical twin state adalah representasi penelitian yang spesifik untuk smart-room yang dievaluasi. Struktur ini bukan ontologi universal dan bukan klaim standar Digital Twin baru.

Implementasi executable berada di [`src/twin_state/canonical.py`](../src/twin_state/canonical.py). Satu raw record diubah secara deterministik menjadi struktur berikut:

```yaml
schema_version: 1.0.0-research
timestamp_utc: '2026-05-19T17:40:02.580071Z'
room_id: unresolved
device_id: RASPBERRY_PI_GATEWAY_001
environment:
  temperature_c: 29.8
  humidity_percent: 82.0
electrical:
  voltage_v: 0.0
  current_a: 0.0
  power_w: 0.0
occupancy:
  count: null
data_quality:
  valid: false
  staleness_seconds: null
  flags:
  - room_id_unresolved
  - missing_occupancy_count
provenance:
  source_file_sha256: f15b649397bd7a7387156f5f5f8b5f10307e99582d30d012a9003db9b74dd679
  source_row_number: 2
  source_timestamp_text: '2026-05-19T17:40:02.5800711Z'
  timestamp_policy: converted_offset_to_utc
```

Contoh tersebut adalah keluaran transformer untuk baris pertama data yang dianalisis (baris pertama workbook setelah dua pesan uji dikeluarkan). Sel `Jumlah Orang` pada baris itu kosong, sehingga `occupancy.count` bernilai `null` dan diberi flag `missing_occupancy_count`; nilai kosong tidak diubah menjadi nol. `room_id: unresolved` adalah penanda eksplisit bahwa identitas ruang tidak tersedia pada CSV, bukan nama ruang yang dibuat-buat.

## Aturan field

| Field | Tipe | Aturan |
| --- | --- | --- |
| `schema_version` | string | Versi schema dari konfigurasi |
| `timestamp_utc` | string ISO 8601 | Timestamp aware UTC dengan presisi mikrodetik |
| `room_id` | string | Nilai konfigurasi; `unresolved` sampai pemetaan ruang tersedia |
| `device_id` | string | Harus non-kosong |
| `environment.temperature_c` | float atau null | Numeric finite dan divalidasi terhadap range konfigurasi |
| `environment.humidity_percent` | float atau null | Numeric finite dan divalidasi terhadap range konfigurasi |
| `electrical.voltage_v` | float atau null | Numeric finite dan divalidasi terhadap range konfigurasi |
| `electrical.current_a` | float atau null | Numeric finite dan divalidasi terhadap range konfigurasi |
| `electrical.power_w` | float atau null | Numeric finite dan divalidasi terhadap range konfigurasi |
| `occupancy.count` | integer atau null | Integer non-negatif; missing berbeda dari hasil pengukuran nol |
| `data_quality.valid` | boolean | Hasil validasi timestamp, device, tipe, finite value, integer, dan range |
| `data_quality.staleness_seconds` | float atau null | `null` karena timestamp kamera independen tidak tersedia |
| `data_quality.flags` | daftar string | Kode stabil untuk masalah dan limitation per record |

`room_id_unresolved` tidak menjadikan pengukuran numerik invalid, tetapi tetap dicatat pada setiap state agar keterbatasan spasial tidak hilang. Nilai missing, invalid, non-finite, non-integer, atau di luar range membuat `valid` bernilai `false`; nilai asli tidak dihapus atau diimputasi.

## Semantik waktu dan staleness

Timestamp CSV tanpa suffix dilokalisasikan sebagai UTC sesuai provenance yang telah diverifikasi. Lokalisasi tidak mengubah angka waktu. Teks sumber tetap disimpan pada `provenance.source_timestamp_text`.

CSV hanya menyediakan satu timestamp untuk record gabungan. Karena tidak terdapat timestamp kamera independen, `staleness_seconds` selalu `null` pada Tahap 2. Nilai tersebut tidak boleh diganti nol, karena nol akan menyatakan sinkronisasi sempurna yang tidak dibuktikan oleh data.

## Validasi dan pengujian

`validate_canonical_state_schema()` memeriksa keberadaan field top-level dan nested, tipe nullable yang diizinkan, UTC, finite numeric value, occupancy integer, struktur `data_quality`, dan provenance. Validasi schema dipisahkan dari validitas isi telemetry: record yang memiliki nilai sumber invalid tetap dapat direpresentasikan oleh schema dengan nilai `null` dan quality flag yang sesuai.

Unit test mencakup lokalisasi UTC tanpa pergeseran, konversi timestamp dengan offset, raw-to-canonical valid, invalid timestamp, field wajib hilang, tipe numerik salah, perbedaan missing dan occupancy nol, range violation, preservasi nilai, determinisme, `room_id` unresolved, dan staleness null.

## Evaluasi empiris Tahap 5

Pipeline `src.twin_state.evaluation` menggunakan transformer yang sama terhadap seluruh dataset. Definisi metriknya adalah:

- successful transformation: pemanggilan transformer selesai tanpa exception;
- schema conformity: state hasil transformasi lolos validator struktur dan tipe;
- required-field completeness: proporsi sel non-null untuk delapan field yang diharapkan dari telemetry;
- data-type validity: record tidak memiliki flag invalid numeric, non-finite, atau non-integer;
- timestamp validity: timestamp dapat diparse dan direpresentasikan sebagai UTC;
- value preservation: nilai source yang dapat diparse sama dengan nilai canonical setelah transformasi terdokumentasi;
- determinism: raw record yang sama dengan provenance yang sama menghasilkan dictionary canonical yang identik.

`room_id` tidak dimasukkan ke denominator completeness telemetry karena metadata tersebut memang tidak tersedia pada CSV. `staleness_seconds` juga tidak diperlakukan sebagai missing telemetry; statusnya adalah `unavailable_by_design` sampai tersedia timestamp independen yang memadai.

Hasil aktual dan denominator tersedia pada:

- `results/full_recording/tables/canonical_state_evaluation.csv`;
- `results/full_recording/tables/canonical_field_mapping.csv`;
- `results/full_recording/tables/digital_twin_data_quality.csv`;
- `results/full_recording/metrics/canonical_state_evaluation_manifest.json`.
