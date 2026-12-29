# Provenance data

Seluruh hasil utama berasal dari **satu rekaman lapangan asli**: workbook ekspor Azure `sensor_data_export_2026-05-17_to_2026-05-23.xlsx` (SHA-256 `dd8b5028eda7bca0265da4ada881e1ed1f1ec84afb6b6f0a33cd82f9984f4d29`), 92.160 baris, 19 Mei 2026 17:10 UTC sampai 23 Mei 2026 18:22 UTC. Workbook dikonversi ke CSV tanpa mengubah nilai sel; satu-satunya perlakuan adalah menandai occupancy sebagai missing selama kamera belum menyala. Setiap langkah, aturan, alasan, dan jumlah record terdampak tercatat di [persiapan data](data_preparation.md).

CSV yang dipakai pada versi naskah sebelumnya **bukan salinan utuh** workbook ini: timestamp digeser, 79.280 nilai occupancy diubah, dan nilai nol listrik diganti. Replay 22 kali (2.027.520 baris, sekitar 89,09 hari) dibuat dari CSV tersebut. Keduanya, termasuk tag `experiment-v1.0` dan `experiment-v1.0-evidence`, **ditarik**; lihat [withdrawn/](../withdrawn/README.md).

## Rantai provenance yang digunakan

```text
Physical Room
  → Sensor / Camera
  → ESP32 / Raspberry Pi
  → Gateway
  → Azure / Cloud
  → Historical Storage
  → Workbook Export (.xlsx)
  → Verbatim CSV Conversion
  → Camera-Inactive Occupancy → Missing
  → UTC Normalization
  → Validation
  ├─→ Transformasi dan pemeriksaan Canonical Twin State
  └─→ Agregasi satu menit untuk forecasting
```

| Tahap | Data atau proses | Status bukti |
| --- | --- | --- |
| Physical Room | Ruang fisik yang diamati | Identitas `room_id` tidak terdapat pada CSV |
| Sensor / Camera | Sensor lingkungan dan listrik serta kamera occupancy | Jenis sumber diverifikasi dari implementasi |
| ESP32 / Raspberry Pi | ESP32 menghasilkan telemetry sensor; Raspberry Pi menjalankan deteksi occupancy | Diverifikasi dari implementasi sistem |
| Gateway | Gateway menggabungkan state sensor terbaru dan snapshot kamera terbaru | Diverifikasi dari perilaku kode |
| Azure / Cloud | Pesan dikirim ke layanan cloud/Azure | Diverifikasi dari implementasi |
| Historical Storage | Record gabungan disimpan sebagai histori | Struktur field sesuai ekspor CSV |
| Workbook Export | Workbook ekspor Azure dengan delapan kolom, termasuk `Timestamp` ber-suffix `Z`. Menjadi sumber kedua cabang analisis. | Skema dan checksum diperiksa dari file. Query ekspor tidak tersedia. |
| Verbatim CSV Conversion | `scripts/xlsx_to_csv.py` menyalin teks setiap sel apa adanya | 0 nilai berubah; audit di `results/full_recording/metrics/workbook_conversion_audit.json` |
| Manual Test Messages Removed | Dua pesan uji yang dikirim manual oleh penulis bersama dosen pembimbing dikeluarkan (`scripts/remove_test_messages.py`) | 2 record; 0 nilai dibuat; audit di `results/full_recording/metrics/test_message_audit.json` |
| Camera-Inactive Occupancy → Missing | Occupancy sebelum nilai non-zero pertama (2026-05-22 17:11:19 UTC) ditandai missing (analisis periode kamera aktif) | 67.350 record; 0 nilai dibuat; audit di `results/full_recording/metrics/camera_mask_audit.json` |
| UTC Normalization | Timestamp ber-suffix `Z` dikonversi ke UTC tanpa menggeser jam | Diterapkan oleh `parse_timestamp_utc`; seluruh 92.158 timestamp yang dianalisis dapat diparse |
| Validation | Schema, tipe, missing, duplikasi, gap, range, dan outlier diperiksa | Dijalankan dan diuji di repository ini |
| Canonical Twin State | Raw record dipetakan ke struktur canonical versi penelitian | Diimplementasikan di `src/twin_state/canonical.py` |

## Hubungan field sumber

| Data | Sumber implementasi | Perilaku penyimpanan |
| --- | --- | --- |
| Temperature dan humidity | Field `suhu` dan `kelembaban` dari ESP32 | Disimpan pada record sensor/gateway |
| Voltage, current, dan power | Field `tegangan`, `arus`, dan `daya` dari ESP32 | Disimpan pada record sensor/gateway |
| Occupancy | `jumlahOrang` atau `people_count` dari implementasi penghitung okupansi Raspberry Pi | Dapat disimpan terpisah atau sebagai snapshot terbaru pada gateway. Versi detector yang berjalan selama perekaman belum terverifikasi. |
| Device identity | ID perangkat/gateway | CSV berisi satu ID gateway |
| Waktu | Timestamp perangkat/gateway | CSV hanya mempertahankan satu timestamp gabungan |

Kolom `Daya (W)` diperlakukan sebagai proxy daya satu outlet. Implementasi ESP32 yang diperiksa menghitungnya dari tegangan dikalikan arus tanpa koreksi faktor daya. Versi firmware yang digunakan saat perekaman belum terverifikasi. Analisis mempertahankan skala numerik kolom tersebut.

## Perilaku penggabungan occupancy

Implementasi sumber mempunyai dua jalur:

1. Pesan kamera langsung dapat disimpan pada entitas `PeopleCount` yang terpisah.
2. API lokal gateway mempertahankan nilai terbaru dari ESP32 dan kamera di memori. Pipeline gateway mengambil kedua nilai terbaru tersebut, memberikan timestamp gateway, lalu menulis record sensor gabungan.

Struktur CSV—satu `DeviceID` gateway dan kolom sensor serta occupancy pada record yang sama—konsisten dengan jalur kedua. Namun, CSV tidak menyimpan timestamp pengukuran ESP32, timestamp deteksi kamera, timestamp penggabungan gateway, dan waktu penerimaan Azure sebagai field terpisah.

Dengan demikian, occupancy pada setiap record harus dijelaskan sebagai **latest available camera snapshot**. Data saat ini tidak membuktikan nearest-timestamp synchronization. Occupancy staleness dan synchronization latency tidak dapat dihitung dan tidak boleh diklaim.

Evaluasi Tahap 5 juga tidak mengubah keterbatasan tersebut. Dataset tidak menyediakan timestamp independen untuk `camera capture`, `sensor measurement`, `gateway arrival`, maupun `cloud ingestion`. Oleh karena itu, hasil schema conformity dan temporal integrity pada CSV tidak boleh ditafsirkan sebagai bukti physical-to-digital latency, occupancy staleness, exact camera-sensor synchronization, atau end-to-end synchronization performance.

## Informasi provenance yang masih diperlukan untuk publikasi

- commit sumber implementasi yang digunakan saat ekspor;
- alias resource Azure tanpa kredensial;
- nama table/container histori;
- query atau versi skrip ekspor;
- waktu ekspor dalam UTC;
- identitas fisik ruang untuk `room_id`;
- timestamp independen sensor, kamera, gateway, dan cloud;
- kebijakan filtering, retention, dan deduplication sebelum ekspor.

Repository ini tidak mengklaim latency end-to-end, sinkronisasi sensor secara simultan, efek kausal occupancy, atau fidelity fisik-ke-digital yang lengkap dari CSV saat ini.

## Lineage Decision-Support Scenario Evaluation

Tahap 6 tidak menambahkan sumber pengukuran baru. Lineage evaluasinya adalah:

```text
State satu menit pada waktu t (proxy daya, okupansi, suhu, kelembapan)
  + prediksi held-out treatment occupancy-aware untuk t+30 menit
  → alignment one-to-one berdasarkan timestamp_utc
  → forecast_delta_w = forecast_power_30m_w - current_power_w
  → rule engine dari configs/decision_support.yaml
  → recommendation trace dan consistency checks
```

`device_id` diambil dari ringkasan eksplorasi data. `room_id` tetap `unresolved` sesuai konfigurasi eksperimen. Prediksi berasal dari `occupancy_multivariate_ridge` Tahap 4. Evaluator aturan membaca prediksi tersimpan dan state satu menit tanpa melatih ulang model atau membaca objek canonical yang diserialisasi.
