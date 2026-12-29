# REVIEW_FACTS — Audit read-only untuk komentar reviewer ronde 2

Tanggal audit: 2026-11-30. Mode: READ-ONLY. Tidak ada perubahan pada kode, konfigurasi, hasil, prediksi, atau tag `experiment-v1.0` / `experiment-v1.0-evidence`. Semua file baru hanya ada di `review_round2/`.

Singkatan repo:
- **[DD]** = `~/Documents/dashboard_digitaltwin` (firmware `sensor iot/src/main.cpp`, gateway Pi, Azure Functions, dashboard)
- **[DT]** = `~/Documents/jurnal_penelitian/Digital_Twin/dashboard_digitaltwin` (salinan lain yang lebih baru: `sensor_iot/esp32_main.cpp`, Azure Functions `ExportSensorData`, `AvroToTable`)
- **[NJ]** = `~/Documents/new_jurnal` (eksperimen)

Ada dua salinan repo dashboard. Isi `main.cpp` [DD] dan `esp32_main.cpp` [DT] **berbeda** (2.065 vs 2.475 baris), tetapi logika pengukuran daya keduanya sama. `people_counter_yolo.py` di kedua repo **identik byte per byte**.

> **Catatan pembuka: data mentah adalah 22 kali replay dari ±4 hari data.**
> `[NJ] data/raw/sensor_data.csv` berisi 2.027.520 baris = 22 × 92.160. Ke-22 blok **identik** pada keenam kolom nilai (Suhu, Kelembaban, Tegangan, Arus, Daya, Jumlah Orang). Timestamp tiap blok sama dengan blok 0 ditambah offset konstan kelipatan 4 hari 01:11:14,83 (lihat `replication_check.csv`). Blok 0 mencakup 2026-02-23 23:14 s.d. 2026-02-28 00:25 UTC. Seluruh file mencakup s.d. 2026-05-24 01:22 UTC.
> Konsekuensinya: (i) partisi train/validation/test kronologis (70/15/15, `configs/experiment.yaml:73-75`) berisi urutan nilai yang sama, hanya dengan stempel waktu berbeda. (ii) Profil per jam dari data penuh "terdatarkan", karena offset 01:11 menggeser jam-dalam-hari setiap blok. Karena itu poin B dilaporkan untuk **data penuh** (yang dipakai pipeline) dan **blok 0** (observasi unik).
> Temuan ini sejalan dengan `jurnal_penelitian/docs/METHODOLOGY.md:44-60`, yang menyebut CSV 2.027.520 baris sebagai "replay deterministik dari blok historis turunan yang telah ditransformasi" dan menyatakan "Script transformasi legacy tidak tersedia".

---

## A. Pengukuran daya (dashboard_digitaltwin)

### A1. Sensor/library tegangan, arus, daya
- **Tegangan: ZMPT101B**, analog ke ADC ESP32. **Arus: SCT013-000** (CT 100 A/50 mA), analog ke ADC. Suhu/kelembapan: DHT11.
- Tidak ada library sensor daya. `platformio.ini` [DD] hanya memuat DHT, Adafruit Unified Sensor, PubSubClient, ArduinoJson, dan IRremoteESP8266. **PZEM-004T, INA219, ACS712: TIDAK DITEMUKAN.**
- Bukti [DD] `sensor iot/src/main.cpp`:
  - `:108-117` `#define ZMPT101B_PIN 35` … `#define VOLTAGE_CALIBRATION 153.0`
  - `:119-125` `#define SCT013_PIN 32`, `#define BURDEN_RESISTOR 1000.0`, `#define CURRENT_CALIBRATION 300.0`, `#define CURRENT_THRESHOLD_MIN 0.1 // Arus minimum (0.1A = ~22W)`
  - `:1403-1462` `readACVoltage()`: 2.000 sampel `analogRead`, RMS dengan offset DC dinamis, dikali 153.
  - `:1467-1534` `readACCurrent()`: 2.000 sampel, RMS **tanpa bias** ("half-wave rectified", komentar `:1471-1472`), `rmsCurrent = (rmsVoltage / BURDEN_RESISTOR) * CURRENT_CALIBRATION` (`:1507`).
- [DT] `sensor_iot/esp32_main.cpp:293` `#define ZMPT101B_PIN 34` (pin beda), `:305` `#define SCT013_PIN 32`.

### A2. Apakah "Daya" active power atau V × I?
- **Dihitung di firmware = Tegangan × Arus (daya semu), bukan active power dari sensor.**
- [DD] `main.cpp:1918-1924`:
  ```cpp
  if (voltageData.isConnected && currentData.isConnected) {
    power = voltageData.voltage *
            currentData.current; // P = V × I (apparent power)
  ```
  `:1399` `float power; // Daya (W) = Tegangan × Arus`. [DT] `esp32_main.cpp:2213` sama persis.
- Dikirim sebagai `doc["daya"] = round(power * 10) / 10.0;` ([DD] `:1997`).
- Daya = 0 bila salah satu sensor dianggap tidak terhubung, termasuk arus < 0,1 A (`:1519-1527`).
- Cek data [NJ]: |V×I − Daya| maks 1,252 W, rata-rata 0,549 W. **100 %** baris berada dalam batas galat pembulatan (V 0,1; I 0,01; P 0,1). Jadi kolom `Daya (W)` di CSV konsisten dengan V×I yang dihitung sebelum pembulatan (`power_vs_vxi_check.csv`).

### A3. Power factor, energi (kWh), frekuensi
- **Power factor: TIDAK DITEMUKAN** di firmware maupun backend. ("Power factor" di [DT] `OnlineACRecommendation/index.js:120` hanyalah komentar bobot heuristik `if (daya > 100) recommendedTemp += …`, bukan cos φ.)
- **Energi kWh: TIDAK DITEMUKAN** di firmware/payload/tabel. Energi hanya dihitung di dashboard [DT] dari integral daya (`view_virtual/src/composables/useTelemetry.js:124` "Energi adalah integral dari proksi daya legacy V×I").
- **Frekuensi listrik: TIDAK DITEMUKAN.** Hit "frequency" hanya `IR_SEND_FREQUENCY_KHZ = 38` (carrier IR, [DD] `:154`) dan `getCpuFrequencyMhz()` ([DT] `:2393`).
- Field payload ESP32 yang terkait listrik hanya: `tegangan`, `arus`, `daya`, `status_tegangan`, `status_arus` ([DD] `main.cpp:1993-2001`).

### A4. Bagaimana "Jumlah Orang" dihasilkan
- **Detector:** YOLOv3-tiny (OpenCV DNN, COCO kelas 0 "person"), dengan fallback Haar cascade wajah bila YOLO mendeteksi 0 orang.
  - `raspberry-pi/people_counter_yolo.py:4` "Menggunakan YOLO v3-tiny + Face Detection"; `:100-102` bobot `yolov3-tiny.weights` dari pjreddie; `:369` `if class_id == 0 and confidence > CONFIDENCE_THRESHOLD`; `:160-161` `haarcascade_frontalface_default.xml`; `:557-568` `detect_combined`: `if yolo_count > 0: return … else: face_count … = detect_faces(frame)`.
  - Parameter: `:55` `CONFIDENCE_THRESHOLD = 0.40`, `:56` `NMS_THRESHOLD = 0.4`, `:58` `INPUT_SIZE = 416`.
- **Interval kirim:** `:57` `PUBLISH_INTERVAL = 5` detik, dicek di `:601` `if current_time - last_publish > PUBLISH_INTERVAL`. Nilai yang dikirim adalah hitungan **frame terakhir** (bukan rata-rata/maks), `:590-591` `count, detected_frame = detect_combined(frame); people_count = count`.
- **Payload:** `:259-265` `{"deviceId", "jumlahOrang": count, "timestamp": datetime.now().isoformat(), "location": "Ruang Server", ...}`. Timestamp memakai **waktu lokal Pi tanpa zona waktu** (`:262`).
- **Malam/gelap:** **TIDAK DITEMUKAN** logika khusus (cek kecerahan, IR, mode malam). Frame gelap diproses detector yang sama.
- **Saat kamera mati / gagal baca:**
  - Kamera gagal init → program berhenti, tidak ada kiriman (`:749-751`).
  - `camera.read()` gagal → `continue` tanpa publish (`:582-584`).
  - Model YOLO tidak ter-load → `detect_people_yolo` mengembalikan `0` (`:339-341`), lalu fallback wajah.
  - **Default 0 di sisi cloud:** [DT] `AvroToTable/index.js:81` `people_count: data.camera?.people_count || 0`. Jika blok `camera` tidak ada dalam pesan gateway, okupansi disimpan sebagai **0**, tidak bisa dibedakan dari "0 orang". Pola sama di [DD] `IoTHubToStorage/index.js:56` `count: parseInt(sensorData.jumlahOrang ?? 0)`.
- **Penggabungan daya + okupansi dalam satu baris:** CSV [NJ] hanya berisi `DeviceID = RASPBERRY_PI_GATEWAY_001` (2.027.520/2.027.520). Format pesan gateway `{esp32:{…}, camera:{people_count}, gateway:{…}}` terlihat di [DT] `AvroToTable/index.js:57-81` dan `SaveSensorData/index.js:127-149`. **Kode gateway Raspberry Pi yang menggabungkan ESP32 + kamera dan menulis `RASPBERRY_PI_GATEWAY_001`: TIDAK DITEMUKAN** di kedua repo. Aturan sinkronisasi waktu dan pengisian okupansi antar-sampel tidak dapat diverifikasi.
- Kolom CSV `Daya (W)`, `Jumlah Orang` cocok dengan header ekspor [DT] `ExportSensorData/index.js:60`, dengan `entity.jumlahOrang ?? entity.people_count ?? ''` (`:112`). Catatan: header ekspor tersebut `Timestamp (UTC), Timestamp (WIB)`, sedangkan CSV [NJ] hanya `Timestamp`, jadi CSV [NJ] **bukan** keluaran langsung fungsi ini.

### A5. Mode dummy/simulasi/random/replay/seed
| Lokasi | Perilaku | Menulis ke Azure/CSV? |
|---|---|---|
| [DD]/[DT] `view_virtual/src/composables/useAPI.js:115-161` `generateDummyData()` (`Math.random`) | Aktif bila GET API gagal (`:120`, `:127`); hanya mengisi grafik di browser | **Tidak.** Hanya `axios.get` (`:39`, `:65`, `:91`) |
| [DD] `AdminDashboard.vue:282` "Gunakan data dummy jika backend tidak tersedia" | Opsi UI | Tidak ditemukan jalur tulis |
| [DD] `DashboardHome.vue:233-237` `handlePeopleCountUpdate` → `savePeopleCount` → `POST /people/save` (`useMQTT.js:158-176`, `deviceId: 'WEB_CAMERA_001'`) | Kamera **browser** menulis ke tabel `PeopleCount` Azure | **Ya, ke Azure**, tetapi dengan `deviceId` berbeda. Tidak muncul di CSV [NJ] (hanya ada `RASPBERRY_PI_GATEWAY_001`) |
| [DT] `SaveSensorData/index.js:60-104` mode `benchmark` (`sourceType: "historical_replay"`, `physicalSensorLive: false`) | Probe replay historis untuk uji latensi Azure | Ke **tabel benchmark terpisah** (`tableName: BENCHMARK_TABLE`), bukan tabel sensor |
| [DT] `useTelemetry.js:54-59` | Dashboard [DT] hanya menerima `source_type === 'historical_replay'` | Baca saja |
| `Math.random()` di `IoTHubToStorage:47`, `SaveSensorData:73`, `SavePeopleCount:78`, `AvroToTable:54` ([DT]) | Hanya sufiks `rowKey` | Tidak memengaruhi nilai |

- **Simulator/random yang menghasilkan nilai sensor lalu menulis ke Azure atau CSV: TIDAK DITEMUKAN** di kedua repo.
- **Replay pada CSV eksperimen: DITEMUKAN secara empiris** (lihat catatan pembuka). Skrip yang membuat 22 blok tersebut **TIDAK DITEMUKAN** di [DD], [DT], maupun [NJ].

---

## B. Profil data (new_jurnal)

Skrip: `review_round2/profile_analysis.py`. **`scripts/build_hourly_profile.py` tidak dijalankan**, karena skrip itu menimpa `results/tables/hourly_profile*.csv` (`:124-151`). Aturan waktu sama dengan pipeline: timestamp naive = UTC (`configs/experiment.yaml:7`, `:48`). Statistik dihitung pada **rekaman mentah** (bukan grid 1 menit), sama seperti `build_hourly_profile.py`.

### B6. Tabel per jam UTC
File lengkap: `hourly_profile_utc_full.csv`, `hourly_profile_utc_block0.csv`, `hourly_profile_wib_full.csv`. Daya dalam W.

**Data penuh (2.027.520 rekaman; yang dikonsumsi pipeline)**

| Jam UTC | n | Mean | Median | P5 | P25 | P75 | P95 | Max | Okup. mean | Okup. SD | Prop. okup=0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 00 | 85,024 | 37.01 | 37.0 | 32.6 | 35.3 | 38.8 | 41.3 | 484.0 | 3.12 | 1.38 | 0.046 |
| 01 | 84,805 | 37.07 | 37.0 | 32.6 | 35.3 | 38.9 | 41.5 | 484.0 | 3.14 | 1.41 | 0.047 |
| 02 | 84,461 | 37.12 | 37.1 | 32.7 | 35.2 | 39.0 | 41.5 | 484.0 | 3.12 | 1.42 | 0.051 |
| 03 | 84,725 | 37.11 | 37.1 | 32.7 | 35.3 | 39.0 | 41.5 | 484.0 | 3.09 | 1.39 | 0.048 |
| 04 | 84,480 | 37.07 | 37.1 | 32.7 | 35.3 | 38.9 | 41.5 | 110.0 | 3.14 | 1.36 | 0.045 |
| 05 | 84,499 | 37.01 | 36.9 | 32.6 | 35.3 | 38.8 | 41.5 | 484.0 | 3.15 | 1.35 | 0.043 |
| 06 | 84,443 | 36.98 | 36.8 | 32.6 | 35.2 | 38.7 | 41.8 | 484.0 | 3.07 | 1.37 | 0.049 |
| 07 | 84,550 | 36.96 | 36.7 | 32.6 | 35.2 | 38.8 | 41.9 | 484.0 | 3.05 | 1.40 | 0.054 |
| 08 | 84,437 | 36.98 | 36.7 | 32.7 | 35.1 | 38.9 | 41.8 | 484.0 | 3.05 | 1.42 | 0.056 |
| 09 | 84,461 | 36.93 | 36.7 | 32.6 | 35.1 | 38.8 | 41.6 | 484.0 | 3.06 | 1.38 | 0.051 |
| 10 | 84,292 | 36.91 | 36.7 | 32.7 | 35.2 | 38.7 | 41.5 | 110.0 | 3.10 | 1.40 | 0.057 |
| 11 | 84,326 | 36.95 | 36.8 | 32.6 | 35.2 | 38.8 | 41.5 | 484.0 | 3.08 | 1.38 | 0.052 |
| 12 | 84,210 | 36.91 | 36.7 | 32.6 | 35.1 | 38.8 | 41.3 | 484.0 | 3.03 | 1.38 | 0.056 |
| 13 | 84,326 | 36.92 | 36.7 | 32.6 | 35.1 | 38.8 | 41.5 | 484.0 | 3.05 | 1.41 | 0.060 |
| 14 | 84,461 | 36.95 | 36.8 | 32.6 | 35.1 | 38.9 | 41.5 | 484.0 | 3.06 | 1.38 | 0.048 |
| 15 | 84,592 | 36.98 | 36.8 | 32.6 | 35.1 | 38.9 | 41.9 | 484.0 | 3.02 | 1.38 | 0.051 |
| 16 | 84,551 | 36.98 | 36.8 | 32.4 | 35.1 | 38.9 | 42.1 | 110.0 | 3.06 | 1.37 | 0.050 |
| 17 | 84,401 | 36.83 | 36.7 | 32.2 | 35.0 | 38.7 | 41.7 | 484.0 | 3.10 | 1.37 | 0.047 |
| 18 | 84,115 | 36.74 | 36.5 | 32.3 | 35.0 | 38.6 | 41.3 | 484.0 | 3.06 | 1.37 | 0.048 |
| 19 | 84,100 | 36.77 | 36.5 | 32.4 | 35.0 | 38.6 | 41.5 | 484.0 | 3.05 | 1.40 | 0.056 |
| 20 | 84,280 | 36.70 | 36.5 | 32.3 | 34.8 | 38.6 | 41.5 | 484.0 | 3.09 | 1.41 | 0.055 |
| 21 | 84,640 | 36.74 | 36.6 | 32.3 | 34.9 | 38.6 | 41.5 | 484.0 | 3.08 | 1.40 | 0.052 |
| 22 | 84,712 | 36.84 | 36.7 | 32.5 | 35.1 | 38.7 | 41.4 | 484.0 | 3.13 | 1.37 | 0.043 |
| 23 | 84,629 | 36.93 | 36.8 | 32.6 | 35.2 | 38.7 | 41.3 | 484.0 | 3.14 | 1.36 | 0.046 |

Rentang mean daya per jam hanya 36,70–37,12 W (0,42 W). Ini **artefak replay**, bukan bukti tidak adanya pola harian.

**Blok 0 (92.160 rekaman unik, ±4 hari)**

| Jam UTC | n | Mean | Median | P5 | P25 | P75 | P95 | Max | Okup. mean | Okup. SD | Prop. okup=0 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 00 | 4,265 | 38.18 | 38.4 | 35.8 | 37.5 | 38.9 | 40.0 | 44.1 | 3.76 | 1.43 | 0.000 |
| 01 | 3,743 | 39.00 | 39.1 | 36.4 | 38.2 | 39.9 | 40.8 | 54.6 | 4.26 | 0.97 | 0.000 |
| 02 | 3,844 | 39.20 | 39.2 | 37.6 | 38.4 | 39.9 | 40.9 | 42.6 | 3.30 | 1.67 | 0.063 |
| 03 | 3,926 | 38.56 | 38.6 | 36.8 | 37.9 | 39.3 | 40.1 | 41.7 | 3.16 | 0.92 | 0.000 |
| 04 | 3,883 | 38.26 | 38.2 | 36.2 | 37.2 | 39.3 | 40.5 | 59.4 | 3.84 | 0.86 | 0.000 |
| 05 | 3,928 | 37.80 | 37.1 | 35.4 | 36.3 | 39.2 | 42.0 | 49.4 | 3.24 | 1.22 | 0.000 |
| 06 | 3,837 | 37.74 | 36.5 | 34.7 | 35.8 | 38.2 | 43.2 | 45.3 | 2.43 | 1.13 | 0.062 |
| 07 | 3,840 | 37.17 | 35.9 | 34.3 | 35.3 | 39.8 | 42.7 | 44.1 | 3.33 | 1.42 | 0.045 |
| 08 | 3,777 | 37.28 | 36.3 | 34.5 | 35.4 | 38.5 | 42.1 | 44.5 | 2.49 | 1.48 | 0.127 |
| 09 | 3,692 | 36.40 | 36.0 | 34.4 | 35.1 | 37.5 | 39.6 | 41.7 | 3.39 | 1.41 | 0.079 |
| 10 | 3,794 | 36.57 | 36.0 | 34.0 | 35.0 | 37.8 | 41.1 | 52.3 | 2.99 | 1.50 | 0.110 |
| 11 | 3,764 | 37.66 | 37.6 | 35.1 | 36.1 | 39.2 | 40.3 | 41.8 | 2.21 | 1.26 | 0.123 |
| 12 | 3,775 | 36.44 | 35.8 | 33.1 | 34.5 | 38.5 | 40.9 | 45.4 | 2.72 | 1.53 | 0.141 |
| 13 | 3,774 | 37.45 | 37.2 | 34.1 | 35.3 | 39.5 | 41.0 | 55.4 | 2.91 | 1.28 | 0.047 |
| 14 | 3,850 | 36.51 | 35.7 | 33.1 | 34.4 | 39.2 | 41.5 | 43.1 | 2.29 | 1.11 | 0.076 |
| 15 | 3,801 | 37.85 | 37.7 | 32.5 | 34.1 | 41.2 | 44.1 | 47.4 | 2.64 | 1.08 | 0.047 |
| 16 | 3,883 | 37.30 | 37.4 | 31.2 | 33.4 | 42.4 | 43.5 | 49.5 | 2.87 | 1.13 | 0.016 |
| 17 | 3,751 | 34.42 | 34.6 | 29.9 | 32.7 | 36.2 | 38.2 | 42.4 | 3.22 | 1.29 | 0.000 |
| 18 | 3,654 | 35.20 | 35.2 | 32.6 | 34.1 | 36.0 | 38.4 | 39.8 | 2.34 | 1.26 | 0.096 |
| 19 | 3,653 | 34.04 | 34.2 | 31.6 | 33.0 | 35.1 | 36.2 | 52.7 | 3.32 | 1.58 | 0.074 |
| 20 | 3,789 | 33.89 | 33.8 | 31.3 | 32.6 | 35.4 | 36.6 | 38.2 | 3.25 | 1.54 | 0.126 |
| 21 | 3,962 | 34.86 | 34.9 | 31.9 | 33.2 | 36.6 | 37.7 | 110.0 | 3.11 | 1.32 | 0.000 |
| 22 | 3,799 | 36.20 | 36.3 | 32.6 | 34.7 | 37.8 | 39.0 | 40.0 | 3.49 | 1.10 | 0.000 |
| 23 | 4,176 | 37.90 | 37.9 | 35.4 | 36.6 | 39.0 | 39.8 | 484.0 | 3.35 | 1.15 | 0.000 |

Rentang mean daya per jam 33,89–39,20 W (5,3 W). Okupansi selalu dalam 0–5 orang.

### B7. Persentil daya keseluruhan (`power_percentiles.csv`)

| | P1 | P5 | P25 | P50 | P75 | P95 | P99 | Max | n > 100 W |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Penuh | 30.90 | 32.50 | 35.10 | 36.80 | 38.80 | 41.60 | 43.46 | 484.0 | **44** (0,0022 %) |
| Blok 0 | 30.90 | 32.50 | 35.10 | 36.80 | 38.80 | 41.60 | 43.46 | 484.0 | **2** |

44 = 22 × 2: satu rekaman 484,0 W (220,0 V × 2,2 A; baris pertama CSV) dan satu 110,0 W per blok. Persentil identik karena replikasi. Tidak ada rekaman 0 W, padahal firmware menulis 0 W bila arus < 0,1 A (A2); minimum data 25,4 W.

### B8. Variabilitas okupansi (`occupancy_summary.csv`, `occupancy_per_day.csv`)

| Metrik | Penuh | Blok 0 |
|---|---:|---:|
| SD okupansi keseluruhan | 1,387 | 1,387 |
| SD dari mean harian (UTC) | 0,316 (91 hari) | 0,784 (6 tanggal, 2 tanggal parsial) |
| SD dari mean per jam UTC | 0,038 | 0,515 |
| SD dalam-hari: rentang (median) | 0,44–1,52 (1,38) | 0,44–1,46 |
| SD dalam-jam: rentang | 1,35–1,42 | 0,86–1,67 (tabel B6) |

Blok 0 per hari (UTC): 02-24 mean 2,93 SD 1,35; 02-25 3,17/1,43; 02-26 2,70/1,46; 02-27 3,48/1,17 (min 1); 02-23 & 02-28 parsial (241 & 477 rekaman).

**Okupansi = 0 pada jam 00–05** (jam 0,1,2,3,4,5 inklusif):

| Jendela | Penuh: n nol / n total | Blok 0: n nol / n total | Blok 0: jam dengan nol |
|---|---:|---:|---|
| 00–05 **UTC** | 23.802 / 507.994 (4,7 %) | 244 / 23.589 (1,0 %) | hanya 02 UTC |
| 00–05 **WIB** (= 17–22 UTC) | 25.407 / 506.248 (5,0 %) | 1.102 / 22.608 (4,9 %) | 18, 19, 20 UTC |

Jadi okupansi **pernah** 0 di kedua jendela, tetapi jarang. Pada 00–05 WIB, rata-rata okupansi blok 0 ±3 orang (jam 17–22 UTC: 3,22; 2,34; 3,32; 3,25; 3,11; 3,49), untuk kamera berlabel `"location": "Ruang Server"` (A4).

### B9. Figure
- `review_round2/hourly_profile.png`: data penuh, 2 panel (a) daya, (b) okupansi; garis mean + pita P25–P75; font 10–12 pt; 300 dpi (2100 × 1800 px).
- `review_round2/hourly_profile_block0.png`: format sama untuk blok 0 (disarankan bila reviewer menanyakan pola harian nyata).

---

## C. Fitur

### C10. Daftar fitur (`configs/features.yaml`; definisi di `src/features/time_series.py:75-212`)
Semua fitur pada grid 1 menit (`features.yaml:3`), berbasis UTC (`time_series.py:309` `pd.date_range(..., freq="1min", tz="UTC")`). Rolling bersifat backward dengan `min_periods = window` (okupansi: `:363-366`; daya didefinisikan dengan pola yang sama di `:94-112`).

**16 fitur — `historical_power_ridge` (`features.yaml:10-26`)**
| # | Fitur | Definisi |
|---|---|---|
| 1 | `power_w` | Mean daya dalam bin menit t |
| 2–5 | `power_lag_{1,5,15,30}m` | Daya pada t−1, t−5, t−15, t−30 menit |
| 6–8 | `power_rolling_mean_{5,15,30}m` | Mean daya t−(w−1)…t |
| 9–11 | `power_rolling_std_{5,15,30}m` | SD sampel daya t−(w−1)…t |
| 12 | `hour_of_day_sin` | sin(2π · menit_dalam_hari / 1440), menit = jam·60+menit UTC (`:368-371`) |
| 13 | `hour_of_day_cos` | cos(2π · menit_dalam_hari / 1440) (`:372`) |
| 14 | `day_of_week_sin` | sin(2π · dayofweek / 7), Senin = 0 (`:370`, `:373`) |
| 15 | `day_of_week_cos` | cos(2π · dayofweek / 7) (`:374`) |
| 16 | `is_weekend` | 1 jika dayofweek ≥ 5 (Sabtu/Minggu, UTC) (`:375`) |

**20 fitur — `non_occupancy_multivariate_ridge` (control) (`features.yaml:27-47`)** = 16 di atas +
| # | Fitur | Definisi |
|---|---|---|
| 17 | `temperature_c` | Mean suhu dalam bin menit t |
| 18 | `humidity_percent` | Mean kelembapan dalam bin menit t |
| 19 | `voltage_v` | Mean tegangan dalam bin menit t |
| 20 | `current_a` | Mean arus dalam bin menit t |

**31 fitur — `occupancy_multivariate_ridge` (treatment) (`features.yaml:48-79`)** = 20 di atas +
| # | Fitur | Definisi |
|---|---|---|
| 21 | `occupancy_count` | Observasi okupansi valid terakhir dalam bin menit t (`experiment.yaml` `aggregation.occupancy_count: last_valid_observation_within_minute`) |
| 22–25 | `occupancy_lag_{1,5,15,30}m` | Okupansi pada t−1, t−5, t−15, t−30 menit |
| 26, 28, 30 | `occupancy_rolling_mean_{5,15,30}m` | Mean okupansi t−(w−1)…t |
| 27, 29, 31 | `occupancy_rolling_max_{5,15,30}m` | Maks okupansi t−(w−1)…t |

Catatan: fitur kalender dihitung dalam **UTC**, bukan WIB. Pada data replay, nilai daya/okupansi yang sama muncul dengan nilai fitur kalender yang berbeda di setiap blok (offset 4 hari 01:11).

---

## D. Ridge

### D11. Grid alpha dan prosedur pemilihan
- **Grid identik:** `configs/experiment.yaml:64-68` `ridge_alphas: [0.1, 1.0, 10.0, 100.0]`, metrik `:69` `model_selection_metric: validation_mae`.
- **Prosedur identik:** `src/forecasting/occupancy_ablation.py:223-229` memanggil fungsi yang sama dengan `alphas` yang sama:
  ```python
  alphas = [float(value) for value in config["forecast"]["ridge_alphas"]]
  control_audit, ... = fit_ridge_with_validation(usable, BASELINE3_FEATURES, alphas, CONTROL_MODEL)
  treatment_audit, ... = fit_ridge_with_validation(usable, OCCUPANCY_TREATMENT_FEATURES, alphas, TREATMENT_MODEL)
  ```
  Keduanya memakai himpunan sampel `usable` yang sama (common samples, `:218-219`).
- `fit_ridge_with_validation` (`src/forecasting/pipeline.py:79-124`): `StandardScaler` di-fit pada train saja (`:88-91`); `Ridge(alpha)` di-fit pada train (`:98-100`); pilih alpha dengan MAE validasi terkecil, seri dipecah ke alpha terkecil: `min(tuning_rows, key=lambda row: (row["validation_mae_w"], row["alpha"]))` (`:115`).
- Ada pemeriksaan otomatis `tuning_budget_equal`: `control_alphas == treatment_alphas` (`occupancy_ablation.py:338-346`).
- **Alpha terpilih** (`results/metrics/occupancy_ablation_manifest.json`):
  - Control (20 fitur): **α = 0,1** (`:51`)
  - Treatment (31 fitur): **α = 10,0** (`:103`)
- Tabel tuning (`results/tables/occupancy_ablation_validation_tuning.csv`): selisih MAE validasi antar-alpha sangat kecil. Control: 1,074802–1,074996 W (rentang 0,00019 W). Treatment: 1,065041–1,065064 W (rentang 0,00002 W). Pilihan alpha praktis tidak memengaruhi hasil.
- Untuk konteks (bukan pertanyaan D11): `forecast_run_manifest.json` memuat α = 100,0 (`:22`, `historical_power_ridge`) dan α = 0,1 (`:66`).

---

## Daftar file di `review_round2/`
| File | Isi |
|---|---|
| `REVIEW_FACTS.md` | Dokumen ini |
| `profile_analysis.py` | Skrip analisis B6–B9 (hanya menulis ke folder ini) |
| `replication_check.csv` | 22 blok: rentang waktu, identik-nilai, offset waktu |
| `hourly_profile_utc_full.csv`, `hourly_profile_utc_block0.csv`, `hourly_profile_wib_full.csv` | Tabel per jam (B6) |
| `power_percentiles.csv` | Persentil + hitungan > 100 W (B7) |
| `occupancy_summary.csv`, `occupancy_per_day.csv` | Variabilitas okupansi, nol malam (B8) |
| `power_vs_vxi_check.csv` | Konsistensi Daya vs V×I (A2) |
| `hourly_profile.png`, `hourly_profile_block0.png` | Figure 300 dpi (B9) |

Reproduksi: `python3 review_round2/profile_analysis.py` dari root [NJ].

Status git sebelum audit (bukan perubahan audit ini): `results/metrics/decision_support_manifest.json` dan 4 notebook sudah berstatus modified sejak awal sesi.
