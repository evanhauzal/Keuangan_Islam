# UAT manual HIKMAH — lembar uji pengguna

Gunakan data contoh, bukan data pribadi keluarga. Isi kolom hasil dengan **PASS** hanya bila angka atau pesan yang diminta benar-benar terlihat di layar. Jika layanan tidak bisa dihubungi, tulis **BLOCKED**, bukan PASS.

## Menjalankan aplikasi lokal

1. Dari folder repositori, jalankan Docker Desktop. Aktifkan lingkungan Python proyek (atau buat `.venv` dengan `python -m venv .venv`). Untuk lingkungan baru: `python -m pip install -r requirements.txt`.
2. Jalankan `python scripts/swrl_to_jena.py` (harus 99/99), lalu `docker compose up -d`. Jika baru mengganti OWL/rules, muat ulang dengan `docker compose up -d --force-recreate fuseki` setelah memastikan tidak ada konsultasi yang berjalan.
3. Jalankan `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8765`. Biarkan terminal ini terbuka. Buka <http://127.0.0.1:8765/api/health>: harus `status: OK`, `fuseki: true`. Frontend tersedia dari <http://127.0.0.1:8765/>. Jangan membuka HTML lewat `file://`.
4. Catat browser, perangkat, ukuran layar, serta waktu pengujian. Coba juga pada lebar 390 px melalui mode perangkat di browser. Gunakan Ctrl+F5 setelah pembaruan.

## Mengisi form keluarga

Di **Warisan**, formulir pertama menerima jumlah keluarga dan daftar aset. Formulir **Hitung warisan per orang** di bawahnya menerima satu baris per kerabat dan nilai harta. Keduanya alternatif: tidak perlu mengisi keduanya untuk satu perhitungan.

- Semua hubungan mengacu pada orang yang meninggal. Istri/suami adalah pasangan pewaris; saudara kandung mempunyai ayah dan ibu yang sama, saudara seayah hanya ayah yang sama, saudara seibu hanya ibu yang sama. Jangan menghitung orang yang sama dua kali.
- Untuk contoh individual berikut: pewaris laki-laki, harta `120000000`, biaya jenazah `0`, kewajiban lain `0`, aset terverifikasi `true`, ahli waris lain dan sengketa `false`, kebijakan `KHI_REVIEW`.
- Klik **Tambah kerabat** per orang: ID `p0`, `p1`, dst., hubungan dan jenis kelamin sesuai tabel. Hidup saat pewaris wafat dan hubungan terverifikasi `true`, penghalang `false`.
- Buka **Fakta kasus eksplisit**. Untuk contoh sintetis ini saja: `faktaSilsilahLengkap=true`, `kondisiNenekSudahDiverifikasi=true`; ayah/ibu/kakek hidup `false` kecuali jika tercantum di tabel. Harta bersama dan wasiat `false`. Isi semua kolom jumlah dengan angka nyata: **0 jika dipastikan tidak ada**, lalu ubah yang tercantum di tabel. Tidak perlu mengisi verifikasi cucu/kakek yang tidak digunakan. Dalam kasus nyata jangan menebak `0` untuk fakta yang belum diketahui.
- Klik **Periksa pembagian**. Periksa status dan nominal **setiap ID**, bukan hanya total.

| Uji | Baris kerabat dalam urutan ID; fakta yang berbeda dari nol | Hasil di layar | PASS/FAIL |
|---|---|---|---|
| A | Istri, anak laki-laki; `jumlahIstri=1`, `jumlahAnak=1`, `jumlahAnakLakiLaki=1` | `SUCCESS`; p0 1/8 = Rp15 juta, p1 7/8 = Rp105 juta | ___ |
| B | Saudara kandung laki-laki, perempuan, perempuan; `jumlahSaudaraKandungLakiLaki=1`, `jumlahSaudaraKandungPerempuan=2` | Rp60 / 30 / 30 juta, total Rp120 juta | ___ |
| C | Sama dengan B, gunakan hubungan dan kolom **Seayah**. Kolom Kandung kembali 0. | Rp60 / 30 / 30 juta | ___ |
| D1 | Saudara seibu laki-laki dan perempuan, saudari kandung, nenek dari ibu; `jumlahSaudaraSeibuTotal=2`, `jumlahSaudaraKandungPerempuan=1`, `jumlahNenekPenerimaLayak=1` | Rp20 / 20 / 60 / 20 juta | ___ |
| D2 | Tambah nenek dari ayah pada D1, ganti jumlah nenek menjadi 2 | Rp20 / 20 / 60 / 10 / 10 juta. Kedua nenek **bersama** mendapat Rp20 juta. | ___ |
| F01 | Ayah + ibu; kedua flag hidup `true` | `NEEDS_EXPERT_REVIEW`, alasan, tanpa nominal penerima | ___ |
| F04 | Ayah + putri; `ayahHidup=true`, anak dan putri masing-masing 1 | Sama: review tanpa nominal | ___ |
| F05 | Istri + putri; istri, anak, putri masing-masing 1 | Sama: review tanpa nominal | ___ |

**Kontrol negatif:** ulangi A sambil mengubah **satu hal**: samakan dua ID; ubah jenis kelamin istri menjadi laki-laki; ubah jumlah anak menjadi 2; kosongkan satu jumlah wajib untuk finalisasi; pilih kebijakan klasik review. Semua harus memberi pesan dan tidak membagi nominal. Coba submit formulir kosong serta masukkan `-1` atau `abc` pada nilai rupiah formulir agregat. Pastikan hasil sukses dan tombol distribusi sebelumnya tidak tertinggal. Hasil: ___

## Pembagian aset setelah kewajiban

Pada **formulir pertama** halaman warisan, klik **Muat Contoh Kasus** dan **Jalankan konsultasi**. Dua putra masing-masing berhak atas Rp300 juta dari Rp600 juta. Bagian distribusi baru muncul setelah perhitungan sukses. Gunakan nilai sisa rumah Rp300 juta, mobil Rp150 juta, uang Rp150 juta. Centang kewajiban selesai, lalu cari solusi. Satu penerima mendapat rumah, lainnya mobil + uang; urutan boleh tertukar. Cek tiap aset hanya sekali dan semua hak terpenuhi. Ubah satu data keluarga: hasil dan kontrol distribusi lama harus hilang. Hasil: ___

## Zakat

| Halaman dan tindakan | Harapan | PASS/FAIL |
|---|---|---|
| Zakat Mal → Muat Contoh Kasus → hitung | Simpanan Rp170 juta, nisab Rp127,5 juta dan haul terpenuhi, `WAJIB_DALAM_CAKUPAN`, nominal Rp4,25 juta | ___ |
| Mal: ubah nilai simpanan **dan** minimum basis tetap menjadi `127499999`. Konfirmasi periode, klik **Gunakan periode terverifikasi**, hitung lagi. | Di bawah nisab; `BELUM_DAPAT_DITENTUKAN` dan tidak ada nominal zakat | ___ |
| Zakat Perdagangan → muat contoh → hitung | Kas + stok + piutang Rp300 juta, pengurang Rp40 juta, basis Rp260 juta, nisab dan haul terpenuhi; Rp6,5 juta | ___ |
| Kedua halaman, tanpa tombol contoh: buka halaman dan lihat harga acuan otomatis | Harga Rp/gram, sumber Yahoo dan waktu emas/kurs ditampilkan; kolom harga tidak bisa diisi manual | ___ |
| Putus koneksi Yahoo lalu klik **Perbarui harga** | Harga tidak tersedia ditampilkan, perhitungan riil tidak mengarang nominal; contoh sintetis tetap berlabel demonstrasi | ___ |

## Melaporkan masalah

Salin: **ID uji / tanggal / browser dan perangkat / URL / langkah sejak membuka halaman / data sintetis yang diubah / hasil diharapkan / hasil aktual (status + nominal) / tangkapan layar**. Jika tersedia, tambahkan status HTTP endpoint di tab Network dan pesan Console. Jangan kirim nama keluarga nyata atau kredensial. Prioritaskan nominal yang salah, review yang memperlihatkan nominal, serta tombol distribusi yang masih dapat dipakai setelah data diubah.

## Menjalankan kembali otomasi (QA)

Dari direktori proyek dengan aplikasi aktif pada port di atas:

```powershell
python -m pip install -r tests/e2e/requirements.txt
$env:HIKMAH_BROWSER_CHANNEL='msedge' # untuk Microsoft Edge yang sudah terpasang
python -m pytest tests/e2e -v --tb=short --junitxml=hasil_uji/audit/TAHAP5A_BROWSER.xml
```

Tanpa Edge, jalankan `python -m playwright install chromium` dan biarkan `HIKMAH_BROWSER_CHANNEL` tidak disetel. Untuk port lain, set `HIKMAH_BASE_URL`. Bukti ada di `hasil_uji/browser/screenshots/`, `hasil_uji/browser/network.jsonl` (satu baris per skenario per eksekusi), dan XML. Gunakan dataset pengujian lokal; jangan menguji terhadap data pengguna aktif.
