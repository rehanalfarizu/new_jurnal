# Prompt: Uji coba ulang eksperimen pada data unik 4 hari (blok 0)

Salin seluruh isi di bawah garis ini ke agent coding Anda (Claude Code, Codex, dan sejenisnya) yang dijalankan dari root folder `~/Documents/new_jurnal`.

---

## Konteks

Repo ini berisi eksperimen untuk naskah JISI (ID 2027) "A Canonical-State Digital Twin Framework for Occupancy-Aware Smart-Room Power Forecasting and Decision Support".

Audit menemukan bahwa `data/raw/sensor_data.csv` (2.027.520 baris) adalah **22 blok identik dari 92.160 baris** (sekitar 4 hari, 2026-02-23 23:14 s.d. 2026-02-28 00:25 UTC). Setiap blok hanya digeser timestamp-nya kira-kira 4 hari 01:11:14,83. Karena itu data uji berisi salinan pola data latih, dan hasil di naskah bukan evaluasi di luar sampel yang sebenarnya. Lihat `review_round2/REVIEW_FACTS.md` untuk detailnya.

Tugas Anda: menjalankan ulang seluruh pipeline **hanya pada 92.160 baris unik (blok 0)** di folder terpisah, lalu membandingkan hasilnya dengan hasil lama.

## Aturan wajib

1. **Jangan mengubah apa pun di luar folder `eksperimen_4hari/`.** Ini termasuk `src/`, `configs/`, `scripts/`, `data/`, `results/`, `review_round2/`, dan notebook.
2. **Jangan** melakukan git commit, membuat atau menghapus tag, push, checkout, atau reset. Tag `experiment-v1.0` dan `experiment-v1.0-evidence` tidak boleh disentuh.
3. Semua file baru (data, konfigurasi, skrip pembungkus, hasil, gambar, laporan) hanya ditulis di `eksperimen_4hari/`.
4. Pertahankan semua pengaturan ilmiah agar perbandingannya adil: target t + 30 menit, daftar fitur di `configs/features.yaml`, grid alpha Ridge `[0.1, 1.0, 10.0, 100.0]`, pemilihan via `validation_mae`, pembagian kronologis 70/15/15, scaler di-fit pada data latih saja, interpretasi timestamp sebagai UTC, dan seed 42. **Yang boleh berbeda hanya sumber data dan folder keluaran.**
5. Kalau sebuah pengaturan tidak bisa dipakai pada data 4 hari, **jangan mengubahnya diam-diam.** Hentikan langkah itu, jelaskan masalahnya, dan tuliskan opsi yang tersedia di laporan.
6. Kalau pipeline tidak bisa dijalankan tanpa mengubah kode di `src/`, jangan ubah `src/`. Buat skrip pembungkus di `eksperimen_4hari/scripts/` yang memanggil fungsi yang sama dengan konfigurasi baru. Kalau tetap tidak mungkin, berhenti dan laporkan.
7. Jangan mengedit naskah (.docx) dan jangan menulis teks untuk naskah. Tugas ini hanya menghasilkan angka dan laporan.

## Langkah

### 1. Verifikasi replay
- Pastikan `data/raw/sensor_data.csv` = 22 × 92.160 baris dan setiap blok identik dengan blok 0 pada keenam kolom nilai (Suhu, Kelembaban, Tegangan, Arus, Daya, Jumlah Orang).
- Catat rentang waktu blok 0, offset waktu antarblok, dan SHA-256 file asli.
- Simpan ke `eksperimen_4hari/verifikasi_replay.md`.

### 2. Siapkan data 4 hari
- Ambil 92.160 baris pertama apa adanya, tanpa mengubah nilai maupun timestamp, dan simpan ke `eksperimen_4hari/data/sensor_data_block0.csv`.
- Catat SHA-256 file baru dan pastikan isinya identik dengan baris 1–92.160 file asli.

### 3. Salin dan sesuaikan konfigurasi
- Salin `configs/` ke `eksperimen_4hari/configs/`.
- Ubah **hanya** path data masukan dan path keluaran agar mengarah ke `eksperimen_4hari/`.
- Tulis setiap kunci yang diubah (nilai lama → nilai baru) di `eksperimen_4hari/PERUBAHAN_KONFIGURASI.md`.

### 4. Jalankan pipeline lengkap
Jalankan semua tahap yang menghasilkan angka di naskah, dengan keluaran ke `eksperimen_4hari/results/`:
- a. evaluasi canonical-state (Tabel 4: kelengkapan dan preservasi nilai),
- b. agregasi grid 1 menit dan pembuatan fitur,
- c. prediksi: Persistence dan tiga konfigurasi Ridge (Tabel 5), termasuk alpha terpilih,
- d. ablasi okupansi: control (20 fitur) vs treatment (31 fitur), selisih MAE, dan interval bootstrap moving-block 95%,
- e. decision support: jumlah pemicu tiap aturan DS-RULE, persentase rekomendasi aktif, porsi DS-RULE-003, dan sembilan uji konsistensi (Tabel 6),
- f. profil per jam (UTC) dan persentil daya untuk data 4 hari.

**Perhatian khusus untuk bootstrap:** panjang blok di eksperimen lama adalah 1.440 sampel (24 jam). Pada data 4 hari, partisi uji kira-kira hanya 14 jam, sehingga blok 1.440 kemungkinan lebih panjang dari seluruh data uji. Cek dulu jumlah sampel uji. Kalau 1.440 tidak bisa dipakai:
- jangan ganti diam-diam,
- laporkan jumlah sampel uji yang tersedia,
- jalankan analisis sensitivitas dengan beberapa panjang blok (misalnya 30, 60, 120, dan 240 sampel), dengan label yang jelas sebagai **pengaturan pengganti**, bukan pengaturan asli.

Catat juga berapa sampel yang hilang karena lag dan rolling window 30 menit, dan jumlah sampel latih, validasi, serta uji.

### 5. Bandingkan dengan hasil lama
Buat `eksperimen_4hari/PERBANDINGAN.md` dan `eksperimen_4hari/perbandingan.csv`, berisi tabel **Metrik | Hasil lama (22 blok replay) | Hasil baru (4 hari unik) | Selisih | Catatan** untuk setiap angka yang dilaporkan di naskah, minimal:
- jumlah rekaman, durasi (hari), median interval, jumlah gap > 60 detik,
- jumlah sampel latih, validasi, dan uji,
- MAE, RMSE, dan R² untuk semua model di Tabel 5,
- alpha terpilih untuk control dan treatment,
- selisih MAE okupansi (W dan % dari MAE control) beserta interval bootstrap 95%, dan apakah interval mencakup nol,
- persentase canonical transformation berhasil,
- persentase rekomendasi aktif (lama 23,82%), jumlah per aturan, porsi DS-RULE-003 (lama 97,92%), dan jumlah sampel DS-RULE-001/002 (lama 90 dari 18.126).

Ambil angka lama dari file di `results/` yang sudah ada (baca saja) dan sebutkan nama file sumbernya untuk setiap angka.

### 6. Gambar
Simpan ke `eksperimen_4hari/figures/` (300 dpi, font label minimal 10 pt):
- profil per jam daya dan okupansi untuk data 4 hari,
- perbandingan aktual vs prediksi pada data uji,
- versi baru dari gambar-gambar di naskah yang angkanya berubah.

### 7. Laporan akhir
Tulis `eksperimen_4hari/LAPORAN.md` dalam bahasa Indonesia, berisi:
- ringkasan hasil baru dalam 5–10 poin,
- angka mana yang berubah besar dan mana yang tetap,
- apakah jawaban RQ2 dan RQ3 berubah (misalnya, apakah okupansi masih tidak signifikan),
- semua kendala, pengaturan yang tidak bisa dipakai, dan pengaturan pengganti,
- catatan keterbatasan data yang perlu diketahui penulis: hanya sekitar 4 hari; CSV disebut hasil transformasi yang skripnya tidak tersedia (`jurnal_penelitian/docs/METHODOLOGY.md`); tidak ada nilai 0 W padahal firmware menulis 0 saat arus < 0,1 A; Daya = tegangan × arus (daya semu) tanpa faktor daya; label lokasi kamera "Ruang Server".
- cara mereproduksi: perintah yang dijalankan, versi Python dan library.

Jangan menarik kesimpulan di luar angka. Kalau ragu, tulis sebagai pertanyaan untuk penulis.

## Struktur folder yang diharapkan

```
eksperimen_4hari/
├── PROMPT_UJI_COBA_4_HARI.md
├── verifikasi_replay.md
├── PERUBAHAN_KONFIGURASI.md
├── PERBANDINGAN.md
├── perbandingan.csv
├── LAPORAN.md
├── configs/
├── data/sensor_data_block0.csv
├── scripts/        (hanya kalau perlu skrip pembungkus)
├── results/
└── figures/
```
