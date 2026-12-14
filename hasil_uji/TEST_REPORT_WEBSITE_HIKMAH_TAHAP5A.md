# HIKMAH Tahap 5A — hasil uji website

**Siap untuk UAT manual pada cakupan yang diuji. Playwright: 33 PASS, 0 FAIL, 0 SKIP.** Suite regresi Python masih berstatus FAIL karena enam assertion historis yang sama. Kasus F01/F04/F05 yang dibuka dari browser menampilkan review dan tidak mengeluarkan nominal penerima.

## Lingkungan dan bukti integrasi

- Windows, Python 3.11.9, FastAPI 0.162.0, Uvicorn 0.49.0. Frontend dan API dilayani dari `http://127.0.0.1:8765`. Docker Desktop awalnya tidak aktif; setelah `docker desktop start` dan `docker compose up -d`, `/api/health` memberikan `{"status":"OK","fuseki":true}`.
- Fuseki `stain/jena-fuseki:5.1.0` pada port 3032. SPARQL menghitung **99** `swrl:Imp` pada dataset aktif. Hash SHA-256 OWL dan rules di container cocok dengan berkas lokal (`hasil_uji/audit/TAHAP5A_ENV.txt`). Uji saudara B/C juga memeriksa inferensi final Tahap 4 saat runtime.
- **Browser nyata:** Microsoft Edge berbasis Chromium 158.0.4370.61, headless, dikendalikan Playwright 1.65.2 dan pytest 9.0.1. Instalasi browser bundel Playwright sempat timeout saat mengunduh headless shell; pengujian memakai Edge yang sudah terpasang (`HIKMAH_BROWSER_CHANNEL=msedge`). Desktop 1280×900; emulasi mobile 390×844 dengan sentuhan. Bukan perangkat fisik.
- Tiap tes membuka halaman pada konteks browser baru. Fixture dipindahkan melalui kontrol DOM, atau tombol **Muat Contoh Kasus** pada form agregat/zakat. Submit mengirim request sebenarnya ke server; tes membandingkan JSON respons dengan expected dan elemen yang tampil. Tidak ada intersepsi route, respons mock, atau nominal khusus frontend.
- Eksekusi akhir: **33 screenshot, 0 console error, 0 page exception, 0 request gagal/HTTP ≥400**. Dari halaman: 22 POST warisan, 2 POST CSP, 4 POST zakat mal, 3 POST zakat perdagangan; semuanya HTTP 200, termasuk respons bisnis nonfinal. Lima skenario validasi lokal memeriksa **tidak ada POST**. Tambahan empat pemeriksaan API langsung pada pagar CSP tidak dihitung sebagai tes browser tersendiri. Tidak ada kesalahan CORS pada konfigurasi same-origin yang diuji.
- Bukti: [hasil pytest](audit/TAHAP5A_BROWSER.txt), [JUnit XML](audit/TAHAP5A_BROWSER.xml), [log request/error per tes](browser/network.jsonl), [screenshot per skenario](browser/screenshots/). Nama gambar mengikuti ID tes. Waktu suite browser: 271,32 detik. Dua peringatan deprecation berasal dari import fixture Starlette/TestClient di Python.

## Alur yang terbukti dari layar

| Skenario | Hasil aktual |
|---|---|
| A, desktop dan mobile | Istri `p0` 1/8 Rp15 juta, putra `p1` 7/8 Rp105 juta; total Rp120 juta. |
| B & C, masing-masing satu garis saudara | Satu laki-laki dan dua perempuan: `p0` Rp60 juta, `p1` dan `p2` masing-masing Rp30 juta. |
| D1 & D2 | Dua saudara seibu masing-masing Rp20 juta; saudari kandung Rp60 juta. Satu nenek Rp20 juta atau dua nenek masing-masing Rp10 juta. JSON grup: 1/3, 1/2, 1/6. Hak individual dan total diperiksa terhadap respons live. |
| Semua kasus A–D | `SUCCESS`, `valid`, sumber dan status `FINAL` pada keputusan KB; nilai per ID, pecahan dan status diperiksa pada tampilan. |
| F01 ayah+ibu, F04 ayah+putri, F05 istri+putri | `NEEDS_EXPERT_REVIEW`, alasan ditampilkan, tidak ada pembagian final ataupun tombol distribusi. Peralihan dari kasus agregat sukses ke F05 juga diuji. |
| Data individual | Jumlah bertentangan → `INFERENCE_CONFLICT`; gender tidak cocok dan ID duplikat → `INVALID_INPUT`; jalur cucu tanpa orang tua tercatat dan fakta jumlah tidak diketahui → `INCOMPLETE_DATA`; kerabat wafat serta track klasik → review; ahli waris lain → `OUT_OF_SCOPE`; harta nol → `NO_DISTRIBUTABLE_ESTATE`. Tidak ada nominal penerima. |
| Validasi sebelum submit | Form kosong, biaya wajib kosong, jumlah ahli waris negatif: validasi browser. Aset negatif/bukan angka: pesan validasi rupiah. Tidak ada request perhitungan maupun CSP. |
| Zakat mal | Simpanan Rp170 juta: nisab Rp127,5 juta, haul terpenuhi, wajib Rp4,25 juta. Pada simpanan/riwayat Rp127.499.999: syarat belum terpenuhi, `BELUM_DAPAT_DITENTUKAN`, tanpa nominal. Harga emas negatif ditolak. |
| Zakat perdagangan | Kas/stok/piutang terhitung Rp300 juta; utang yang dapat dikurangkan Rp40 juta, basis Rp260 juta. Nisab dan haul terpenuhi, wajib Rp6,5 juta. Harga emas negatif ditolak. Kasus wajib mal dan perdagangan diulang di viewport mobile. |
| CSP, desktop & mobile | Setelah hasil final dan konfirmasi kewajiban, server menerima fakta + aset tersisa, menghitung ulang hak, dan memberi alokasi senilai Rp300 juta untuk masing-masing dua putra. Rumah dan mobil hanya dialokasikan sekali, uang tidak negatif. Setelah edit, hasil dan tombol lama hilang bahkan jika submit berikutnya diblokir browser. |
| Pagar CSP server | Pengiriman fakta review, konflik, tidak lengkap, serta di luar cakupan langsung ke endpoint CSP mengembalikan status terkait tanpa `alokasi`. |

## Temuan dan perbaikan

Run awal kasus A mencapai API dan menerima keputusan yang benar. Namun hasil `FINAL` juga menampilkan “belum ada hak final”; rupiah tidak diformat konsisten; browser melaporkan pola ID tidak valid dan permintaan ikon 404. Simpanan sebelum perbaikan: [gambar](audit/TAHAP5A_BEFORE.png), [log](audit/TAHAP5A_BEFORE.jsonl). Run akhir kasus yang sama lolos di desktop dan mobile.

Pemeriksaan alur juga menemukan risiko kontrol CSP lama setelah edit, pilihan kebijakan individual yang dikunci di JavaScript, dan akses `reasons` yang hilang pada jalur harta bersih nol. Perubahan teknis dan berkasnya dijelaskan di [changelog](../CHANGELOG_WEBSITE_HIKMAH_TAHAP5A.md). Tidak diperlukan keputusan hukum baru.

## Regresi setelah perbaikan

| Perintah | Hasil |
|---|---|
| `python scripts/swrl_to_jena.py` | **99/99 PASS**. [Log](audit/TAHAP5A_TRANSLATOR.txt). |
| `python tests/test_reasoning.py` | **31/31 PASS** dengan Fuseki nyata. [Log](audit/TAHAP5A_REASONING.txt). |
| `python -m unittest discover -s tests -p "test_*.py" -q` | **FAIL** — `Ran 137 tests`, `failures=6, skipped=1`. [Log asli](audit/TAHAP5A_PYTHON.txt). |

Keenam kegagalan: `test_api.APITests.test_aul_radd` serta `IntegrationLanjutan.test_F01`, `test_F04`, `test_F05`, `test_advanced_hijab_and_rounding`, `test_legacy_opt_in`. Semuanya masih menuntut `SUCCESS` untuk kasus review atau turunannya. Tidak ada kegagalan regresi baru yang muncul.

**Catatan hitung:** [run verbose](audit/TAHAP5A_PYTHON_VERBOSE.txt) memuat 131 metode `ok` dan 6 metode gagal dari 137 yang dijalankan. Satu `setUpClass` (`SroiqDlInference`, pustaka Protégé lokal tidak ditemukan) dilaporkan sebagai skip terpisah, bukan metode yang dijalankan. Ini menjelaskan selisih dengan ringkasan lama yang mengurangkan skip kelas dari 137.

## Batas dan langkah UAT

Hasil ini mencakup Edge lokal pada dua ukuran layar, bukan sertifikasi Safari/Firefox, perangkat fisik, beban paralel produksi, atau deployment beda origin. CSP diuji pada formulir dengan daftar aset aktual; formulir individual hanya menangkap nilai harta dan tidak mengalokasikan barang. Status review menunjukkan batas kebijakan aplikasi.

Mulai [UAT manual](../UAT_MANUAL_HIKMAH.md) dengan A dan F05 secara berurutan, lalu distribusi aset dan dua contoh zakat. Minta pengguna memastikan mereka memahami perbedaan antara nominal hak, usulan alokasi barang, dan hasil yang masih perlu diperiksa ahli.
