# Provenance data

Evaluasi utama manuskrip revisi ronde 2 memakai 92.160 baris dari rekaman asli sekitar empat hari. Replay berisi 22 salinan dengan payload yang sama dan timestamp yang digeser. Rentang kalender replay sekitar 89,09 hari berasal dari penggeseran itu. Artefak eksperimen di `results/` serta tag `experiment-v1.0` dan `experiment-v1.0-evidence` berasal dari replay. Lihat [akses data dan batas verifikasi](reproducibility.md).

## Rantai provenance yang digunakan

```text
Physical Room
  → Sensor / Camera
  → ESP32 / Raspberry Pi
  → Gateway
  → Azure / Cloud
  → Historical Storage
  → CSV Export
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
| CSV Export | Delapan kolom pada CSV historis menjadi sumber kedua cabang. File input eksperimen beku `sensor_data.csv` memuat replay. | Skema diperiksa dari file. Query ekspor tidak tersedia. |
| UTC Normalization | Timestamp tanpa zona waktu diinterpretasikan sebagai UTC tanpa menggeser jam | Asumsi yang didokumentasikan dalam konfigurasi sistem. CSV tidak menyediakan acuan jam independen. |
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
