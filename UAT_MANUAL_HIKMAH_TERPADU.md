# Panduan UAT Manual HIKMAH — Formulir Warisan Terpadu (Tahap 5D)

Gunakan data contoh atau skenario uji sintetis (bukan data pribadi nyata). Tandai **PASS** hanya jika perilaku dan angka yang diminta benar-benar tampil di layar.

## Menjalankan Aplikasi Lokal

1. Pastikan container Fuseki proyek aktif (`docker compose up -d`).
2. Jalankan server API + frontend:
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
3. Periksa `http://127.0.0.1:8000/api/health` → harus `{"status":"OK","fuseki":true}`.
4. Buka `http://127.0.0.1:8000/warisan.html` di browser (desktop dan mode responsif 390 px).

---

## 1. Mengisi Data Pewaris dan Harta (Bagian 1)

1. Pilih **Jenis kelamin pewaris** (`Laki-laki` atau `Perempuan`).
2. Pilih **Sumber Nilai Harta Pewaris**:
   - **Rincian aset** (bawaan): gunakan `+ Tambah Aset` atau tombol cepat (`+ Rumah`, `+ Mobil`, `+ Uang`, `+ Emas`, `+ Piutang`). Isi nama unik, jenis, dan nilai rupiah bulat. Mode ini mengaktifkan fitur pembagian aset CSP jika hasil warisan final.
   - **Total harta sederhana**: masukkan satu angka total harta jika tidak membutuhkan pembagian barang fisik.
3. Jika ada utang, klik **+ Tambah Utang** dan isi nama unik serta nominalnya.
4. Isi **Biaya pengurusan jenazah (Rp)** dan **Wasiat / kewajiban sah lain terverifikasi (Rp)** (isi `0` bila tidak ada).
5. Jawab keempat pertanyaan status harta & kewajiban (`Ya` / `Tidak` / `Belum diketahui`).
6. Periksa kotak **Perkiraan Harta Bersih** di bagian bawah Bagian 1: nilainya otomatis menghitung `Total Harta - Total Utang - Biaya Jenazah - Kewajiban Lain`.

## 2. Menambahkan Ahli Waris (Bagian 2 & 3)

1. Pilih **Hubungan keluarga** pada dropdown, isi **Jumlah orang**, lalu klik **+ Tambahkan**.
   - Contoh: pilih `Anak laki-laki`, jumlah `3` → muncul `p1`, `p2`, `p3`.
   - Coba hapus `p2`, lalu tambah `Anak perempuan` jumlah `1` → `p1` dan `p3` tetap mempertahankan ID-nya, sedangkan entri baru mendapat `p4`.
   - Coba tambah `Ayah` dengan jumlah `2` → sistem menolak di tempat karena ayah biologis maksimal 1.
2. Klik **Detail** pada baris ahli waris bila perlu mengubah:
   - Status hidup saat pewaris meninggal (`Ya` / `Tidak`).
   - Status verifikasi hubungan keluarga dan ada/tidaknya penghalang waris pribadi.
   - Untuk **Cucu**: pilih **Anak dari siapa cucu ini?** dari dropdown orang tua penghubung yang sudah dicatat di Bagian 2.

## 3. Mengisi Verifikasi Kelengkapan Keluarga (Bagian 4)

1. Jawab pertanyaan umum: apakah daftar keluarga sudah lengkap, apakah ada ahli waris lain, apakah ada sengketa/kondisi khusus, serta status hidup ayah, ibu, dan kakek dari garis ayah.
2. Pada **Verifikasi Per Kategori Kerabat**, pilih status masing-masing kategori secara eksplisit (`Terverifikasi: Tidak ada (0)` atau `Terverifikasi sesuai daftar (...)`, atau `Isi angka manual`).
   - Jika ada jawaban yang dibiarkan **Belum diketahui**, sistem tidak akan menebaknya menjadi `0` atau `Tidak`.

## 4. Menghitung Warisan & Membaca Hasil (Bagian 5 & 6)

1. Pilih **Kebijakan pemeriksaan** di Bagian 5 (gunakan `Kompilasi Hukum Islam (KHI) — Cakupan Final Tervalidasi` untuk kasus final yang didukung).
2. Klik **Hitung Pembagian Warisan →**.
3. Cara membaca hasil:
   - **`SUCCESS`**: menampilkan total harta, total kewajiban, harta bersih, metode pembagian, tabel bagian & nominal per ID (`p1`, `p2`, ...), dasar hukum KB, serta detail penalaran.
   - **`INCOMPLETE_DATA`**: menampilkan pesan *"Data keluarga belum lengkap untuk menentukan pembagian final."* beserta daftar kolom yang masih `Belum diketahui` dan tombol **Lengkapi** untuk melompat ke bagian terkait.
   - **`NEEDS_EXPERT_REVIEW`**: menampilkan alasan dan ringkasan kandidat tanpa nominal rupiah maupun tombol CSP.
   - **`OUT_OF_SCOPE`**: menjelaskan bahwa kasus berada di luar cakupan penalaran saat ini tanpa nominal.

## 5. Menggunakan Distribusi Aset CSP

1. Pada formulir Bagian 1, klik **Muat Contoh Kasus** (memuat 2 anak laki-laki `p1` dan `p2`, Rumah Rp300 juta, Mobil Rp150 juta, Uang tunai Rp150 juta).
2. Klik **Hitung Pembagian Warisan →** → hasil `SUCCESS` menampilkan masing-masing Rp300.000.000.
3. Di panel **Pembagian Aset Setelah Kewajiban** sebelah kanan, periksa nilai aset residual yang masih tersedia, centang konfirmasi kewajiban selesai, lalu klik **Cari Solusi Distribusi Aset**.
4. Pastikan satu penerima mendapat `Rumah` dan penerima lainnya mendapat `Mobil` + `Uang tunai` dengan total masing-masing Rp300.000.000, dan ID penerima cocok (`p1`, `p2`).
5. Ubah satu angka di formulir utama → hasil lama dan panel CSP harus langsung hilang.

## 6. Menguji Kasus Review

1. Pilih kasus seperti **Ayah + Ibu** (`F01`), **Ayah + Anak perempuan** (`F04`), **Istri + Anak perempuan** (`F05`), **Cucu garis putri** dengan kebijakan `KHI_PASAL185_REVIEW`, atau kebijakan `SUNNI_KLASIK_REVIEW`.
2. Pastikan hasil berstatus `NEEDS_EXPERT_REVIEW`, tidak menampilkan nominal rupiah, dan tidak memunculkan tombol CSP.

## 7. Melaporkan Bug

Sertakan: **Skenario uji / tanggal / browser & ukuran layar / langkah pengisian / status dan pesan yang tampil di layar / pesan di tab Network atau Console (jika ada) / tangkapan layar**.
