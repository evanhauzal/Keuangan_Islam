# HIKMAH — prototipe knowledge base reasoning

## Panduan aplikasi website

HIKMAH adalah prototipe akademik sistem pakar warisan, zakat mal, dan zakat perdagangan berbasis knowledge-based reasoning dan constraint satisfaction problem (CSP). Hasil bukan fatwa atau penetapan hukum; verifikasi fakta dan validasi pakar diperlukan.

### Instalasi dan menjalankan

Di PowerShell dari direktori proyek, dengan Python 3.11 dan Docker Desktop aktif:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
docker compose up -d
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8765
```

Buka **http://127.0.0.1:8765**, dokumentasi API di http://127.0.0.1:8765/docs, Fuseki di http://127.0.0.1:3032. Bila Fuseki proyek sudah aktif, tidak perlu membuat ulang container. Compose hanya untuk proyek `hikmah-ekonomi`; jangan mengganggu container lain. `FUSEKI_URL` dapat diatur bila endpoint berbeda. Gunakan satu proses Uvicorn: lock konsultasi berlaku per proses saja dan tidak mengisolasi klien Fuseki eksternal. Aplikasi dimaksudkan untuk localhost, bukan layanan publik; tidak ada autentikasi, persistensi, atau isolasi produksi.

Pada instalasi global pengembangan, OR-Tools 9.15 memasang protobuf 6 dan pip melaporkan konflik dengan paket Google AI dan grpcio-status yang sudah ada. Virtual environment baru mencegah pencampuran dependensi tersebut.

### Demonstrasi

Di formulir zakat, setelah mengisi awal/akhir periode tekan **Cari acuan tertinggi dari Yahoo selama periode** untuk melihat maksimum indikatif (`GET /api/harga-emas/historis?mulai=YYYY-MM-DD&akhir=YYYY-MM-DD`, maksimal 731 hari). Endpoint membaca chart harian `GC=F` dan `USDIDR=X`, memasangkan berdasarkan tanggal bursa masing-masing, lalu mencari nilai terbesar dari **high emas × high kurs pada hari yang sama ÷ 31,1034768**. Kedua high mungkin terjadi pada jam berbeda: ini batas atas indikatif pada hari yang memiliki kedua kutipan, bukan harga pasar simultan atau harga ritel Indonesia. Jumlah/tanggal tanpa pasangan (termasuk hari ini yang masih berjalan) dilaporkan dan **tidak diisi dengan angka rekaan**. Tombol pengisian kolom harga hanya menyarankan angka; tidak mencentang konfirmasi. Bila memakai saran untuk bukti periode, pengguna harus memverifikasi hari tanpa kutipan serta batas maksimum riil secara terpisah dan tetap memverifikasi minimum harta harian. Jika tidak ada pasangan data atau Yahoo gagal, harga historis tidak tersedia, bukan angka pengganti. Untuk riwayat yang berubah per hari, impor CSV terverifikasi tetap lebih tepat; maksimum periode yang konservatif dapat gagal membuktikan haul meski data harian sebenarnya memenuhi nisab.

1. Pilih Warisan, klik **Muat Contoh Kasus**, lalu **Jalankan konsultasi**. Contoh dua anak laki-laki menghasilkan hak Rp300 juta masing-masing dari harta Rp600 juta. Setelah mengonfirmasi residual dan kewajiban selesai, pilih **Cari Solusi Distribusi Aset**: solusi dapat berupa rumah untuk satu anak, mobil dan uang untuk anak lainnya.
2. Pilih Zakat Mal dan muat contoh. Data sintetis dan harga ilustrasi menghasilkan Rp4,25 juta bila inferensi berhasil; tombol contoh **tidak** memakai harga pasar.
3. Pilih Zakat Perdagangan dan muat contoh. Aset lancar Rp300 juta dikurangi Rp40 juta menghasilkan basis Rp260 juta dan zakat Rp6,5 juta bila syarat terpenuhi.

Semua contoh sintetis ditandai demonstrasi; hasil dihitung aktual oleh API dan Fuseki, bukan mock. Untuk data riil, lengkapi formulir dan gunakan riwayat harian terverifikasi: impor CSV berheader `tanggal,minimum_basis,maksimum_harga_emas`, atau pilih periode tetap **hanya** jika setiap hari benar-benar terverifikasi dan konfirmasikan. Pilih unit riwayat yang sesuai sebelum memuat CSV/periode. Jangan menganggap contoh atau dua snapshot sebagai bukti haul. Jadwal utang berangsuran diisi satu `tanggal,nominal` per baris; daftar tersebut harus mencakup seluruh saldo belum dibayar.

Di kedua formulir zakat, **harga acuan hari perhitungan** diambil otomatis melalui yfinance di server (`GET /api/harga-emas`); jika pengambilan cookie/crumb yfinance gagal, server mencoba endpoint chart Yahoo Finance langsung untuk simbol yang sama. Kedua jalur wajib memvalidasi simbol, harga positif dan waktu kutipan tidak lebih lama dari 24 jam; jika keduanya gagal, tidak ada harga cadangan buatan. Tidak perlu mengetik harga/tanggal/sumber emas. Saat pengiriman formulir, server mengambil/memakai cache harga terbaru dan mengabaikan harga yang dikirim browser (`harga_otomatis: true`). Acuan dihitung dari `GC=F` (emas berjangka, USD/troy ounce) dan `USDIDR=X` (IDR/USD), dibagi 31,1034768 gram/troy ounce. Ini estimasi pasar **bukan harga emas batangan ritel Indonesia**. Waktu kedua kutipan, sumber, dan tanggal WIB ditampilkan; data lebih lama dari 24 jam, kegagalan kedua jalur Yahoo/koneksi, atau tanggal selain hari ini menolak nominal (`PRICE_UNAVAILABLE`/`OUT_OF_SCOPE`), tidak mengisi angka palsu. Data di-cache paling lama lima menit. Contoh sintetis dan API lama bertanggal historis masih memakai nilai ilustrasi yang diberi label, bukan dianggap kutipan Yahoo. **Harga maksimum harian pada bukti haul tetap perlu verifikasi historis**; satu harga hari ini tidak dapat membuktikan harga setiap hari dalam satu tahun.

### Arsitektur dan CSP

Browser HTML/CSS/JavaScript → FastAPI (`backend/main.py`) → engine warisan/zakat → RDF/SPARQL di Fuseki/Jena → hasil inferensi serta dalil; Python melakukan numeric/temporal reasoning antara dua tahap. OWL dan 31 aturan SWRL beku, diterjemahkan menjadi 31 Jena rules plus satu aturan inheritance. API memakai `extended=True` untuk warisan. Decimal, Fraction, dan integer di luar batas aman JavaScript diserialisasi sebagai string agar tidak kehilangan presisi. `engine/csp_solver.py` menggunakan OR-Tools CP-SAT hanya setelah API menghitung ulang hak individual warisan; frontend tidak boleh memasok hak. CSP mensyaratkan konfirmasi kewajiban selesai dan daftar aset residual benar-benar tersedia, konsisten dengan aset awal dan harta bersih. Aset nonuang dialokasikan utuh tepat sekali; uang dibagi integer rupiah dan setiap hak harus tepat. CSP tidak membuktikan pembayaran kewajiban atau kepemilikan residual secara independen. `OPTIMAL`/`FEASIBLE` adalah solusi terbukti; `INFEASIBLE` berarti model tidak punya solusi; `UNKNOWN` bukan bukti infeasible dan `MODEL_INVALID` adalah masalah model. Batas komputasi 5 detik; penjualan, kompensasi dan kepemilikan bersama hanya saran, bukan solusi otomatis.

File utama: `engine/jena_service.py`, `engine/warisan.py`, `engine/zakat.py`, `engine/csp_solver.py`, `backend/main.py`, `frontend/index.html`, `frontend/warisan.html`, `frontend/zakat-mal.html`, `frontend/zakat-perdagangan.html`, `frontend/style.css`, `frontend/script.js`. `jena/`, `queries/`, `scripts/` dan OWL tetap sumber dan konfigurasi reasoning; `tests/test_csp.py` dan `tests/test_api.py` menambah tes baru tanpa menggantikan suite lama.

Jalankan `python -m unittest discover -s tests -p test_csp.py -v`, `python -m unittest discover -s tests -p test_api.py -v`, `python -m unittest discover -s tests -p test_warisan.py -v`, `python -m unittest discover -s tests -p test_zakat.py -v`, dan `python -u tests/test_reasoning.py` dengan Fuseki aktif. Laporan, log audit, dan bukti browser dikumpulkan di [`hasil_uji/`](hasil_uji/README.md); `hasil_uji/TEST_REPORT.md` memuat hasil dan durasi pengujian historis. Batas domain, riwayat, radd, ketergantungan ontologi, dan sumber fikih selengkapnya tetap berlaku sebagaimana dijelaskan di bawah.

## Modul zakat: cakupan dan audit

`engine/zakat.py` menyediakan `calculate_zakat_mal(data)` dan `calculate_zakat_perdagangan(data)`. `tests/test_zakat.py` berisi tes matematika dan integrasi Fuseki; `engine/jena_service.py` menangani SPARQL, `FUSEKI_URL` (default `http://127.0.0.1:3032/hikmah`), timeout 30 detik dan penghapusan kasus UUID. Instal dependensi dengan `python -m pip install -r requirements.txt`; jalankan Fuseki yang sudah ada, tanpa membangun ulang Docker.

Audit OWL dan Jena yang tersedia:

| Aturan | Premis dan kesimpulan | Dukungan / batas |
|---|---|---|
| AS01 | `Uang` + `simpanan` → `AsetSimpananZakat` | uang tunai dan tabungan |
| AS02 | `Emas` + `simpanan` → `EmasSimpananZakat` | emas simpanan, bukan perhiasan sehari-hari |
| AS03 | `Barang` + `dijual_kembali` → `StokDagang` | persediaan termasuk kendaraan dagang |
| AS04 | `Uang` + `kas_usaha` → `KasDagang` | kas dan rekening usaha |
| AS05 | `Piutang` + `piutang_lancar` → `PiutangDagangLancar` | piutang dapat ditagih, bukan bermasalah |
| AS06 | `Barang` + `pribadi` → `BarangPribadiNonZakat` | rumah/mobil pribadi dikecualikan dari basis ini |
| AS07 | `Barang` + `operasional` → `BarangOperasionalNonZakat` | aset operasional tidak dijual |
| ZK01 | `KasusZakat` dan `nisabTerpenuhi`, `haulTerpenuhi`, `kepemilikanPenuh` semuanya true → `ZakatWajibDalamCakupan` | tidak menginferensikan kesimpulan negatif |

Aturan tidak mengklasifikasikan utang atau menghitung nisab/haul. Sumber harga dan tanggal adalah metadata input, bukan properti OWL baru. Dalil diambil melalui SPARQL dari anotasi OWL, termasuk Al-Baqarah 43 dan 267 serta At-Taubah 34, 35 dan 103. Ayat tersebut tidak dinyatakan secara eksplisit memuat seluruh angka 85 gram, haul dan 2,5%. Sumber teknis: [BAZNAS zakat emas](https://baznas.go.id/zakatemas) dan [BAZNAS zakat perdagangan](https://baznas.go.id/zakatperdagangan); yang terakhir menyebut aset lancar dikurangi utang jangka pendek, 85 gram, satu tahun dan 2,5%. Ketentuan teknis, khususnya kebijakan prototipe di bawah, memerlukan validasi pakar dan bukan fatwa.

### Kebijakan dan batas input

- Uang tunai dan tabungan sejenis dijumlahkan; emas dihitung berat × kadar × harga, bukan ditambah nilai rupiah kedua. Nisab uang setara 85 gram harga input, emas 85 gram murni. Campuran kandidat uang dan emas ditolak `OUT_OF_SCOPE`: kebijakan penggabungan belum ditetapkan. Penghasilan, perak, saham, kripto, perhiasan harian, kepemilikan campuran dan aset kompleks di luar cakupan.
- Harga emas wajib positif dan `tanggal_harga_emas` sama dengan tanggal perhitungan. Formulir hari ini memperoleh tiga nilai tersebut dari backend/yfinance; sumber Yahoo dan kesegaran kutipan diperiksa, tetapi akurasi harga ritel Indonesia tidak dijamin. Nilai manual di contoh API lama tetap hanya untuk pengujian/historis, bukan data pasar terverifikasi. Harga Rp1.500.000 di bawah hanyalah ilustrasi.
- Haul menggunakan `hijridate==2.5.0`, kalender Umm al-Qura. Riwayat agregat harus berurutan tanpa celah hingga tanggal perhitungan dan mencakup minimal satu tahun Hijriah. Setiap hari memuat minimum basis terverifikasi dan maksimum harga terverifikasi; untuk emas unit basis gram murni, untuk lainnya rupiah. Basis usaha historis adalah basis bersih sesudah pengurang yang didukung. Penurunan di bawah nisab mereset awal rangkaian; dua snapshot tidak membuktikan kesinambungan. Jika hari ke-30 tidak ada pada bulan Hijriah tahun berikutnya, hari ke-29 digunakan. Riwayat dan pernyataan verifikasinya berasal dari pengguna dan tidak diaudit secara independen; tanggal pembelian per aset tidak membuktikan sendiri riwayat agregat. Ini kebijakan konservatif prototipe, **bukan** aturan harian eksplisit BAZNAS. Umm al-Qura didukung pada 1343–1500 H; dokumentasi hijridate menyatakan bukan untuk penentuan keagamaan berbasis rukyat.
- Pada zakat mal, `tanggal_mulai_milik` adalah tanggal pertama memiliki **aset simpanan itu**, bukan saat saldo mencapai nisab atau tanggal awal haul. Awal nisab berkelanjutan diambil dari riwayat harian. Jika aset yang masuk basis baru dimiliki **setelah** hari pertama riwayat gabungan, prototipe menolak nominal `INCOMPLETE_DATA`: riwayat gabungan tidak bisa membuktikan kontribusi per aset pada hari sebelumnya. Menambahkan dana ke **aset simpanan yang sudah ada** tidak otomatis mengulang haul; riwayat minimum harian tetap harus mendukungnya. Aplikasi belum menerima rincian harian per aset untuk mengadili aset terpisah yang baru muncul di tengah periode; minta pemeriksaan ahli, jangan mengubah tanggal milik agar hasil lolos. Pilihan `pribadi` dalam formulir zakat mal hanya untuk **barang pemakaian pribadi** (AS06), bukan uang/emas simpanan.
- Pengurang adalah saldo belum dibayar yang jatuh tempo sampai satu tahun kalender Gregorian setelah tanggal perhitungan, inklusif, termasuk tunggakan; 29 Februari dibatasi ke 28 Februari tahun berikutnya. Utang sekaligus memakai `angsuran: []` dan `tanggal_jatuh_tempo`; utang berangsuran memerlukan `jadwal_lengkap: true`, daftar angsuran belum dibayar dengan tanggal dan nominal, serta jumlah tepat sama dengan saldo `nominal`. Angsuran dalam periode dikurangkan meskipun utang asal jangka panjang. Perlakuan periode/tunggakan ini pilihan prototipe yang harus divalidasi, bukan rincian yang seluruhnya ditetapkan halaman BAZNAS.
- Input nominal adalah integer, `Decimal`, atau string desimal; float ditolak. Konteks Decimal 128 digit; input dengan adjusted exponent di atas 30 atau exponent di luar -12 sampai 30 ditolak `OUT_OF_SCOPE`. Nominal rupiah dibulatkan ke rupiah terdekat `ROUND_HALF_UP`; nilai pecahan lain dikembalikan sebagai string desimal eksak. Nama dan ID aset maupun utang harus unik dalam daftar masing-masing.

Stage 1 memasukkan fakta mentah dan mengambil klasifikasi AS01–AS07 dari Jena. Python memakai hasilnya untuk basis, pengurang, nisab dan haul, lalu mengirim fakta boolean dan basis menggunakan properti OWL. Stage 2 meminta kesimpulan ZK01 dan metadata dari Jena; kelas hasil tidak diassert. Tanpa ZK01, `status_kewajiban` adalah `BELUM_DAPAT_DITENTUKAN`, nominal `null`, meskipun `status_syarat_teruji` dapat `BELUM_TERPENUHI`. Missing facts bukan false atau nol. Tidak ada fallback hukum Python saat Fuseki gagal. Snapshot dan klasifikasi diperiksa ulang, tetapi bukan transaksi atomik atau mekanisme keamanan produksi; cleanup `finally` menghapus URI sementara, kegagalan cleanup dilaporkan.

### Contoh pemakaian

Contoh berikut membangkitkan riwayat ilustrasi lengkap, bukan bukti riil; pengguna harus menyediakan data yang benar-benar terverifikasi:

```python
from datetime import date, timedelta
from engine.zakat import calculate_zakat_mal

start, end = date(2025, 11, 1), date(2026, 11, 19)
data = {
    'jenis_konsultasi': 'zakat_mal', 'tanggal_perhitungan': end.isoformat(),
    'harga_emas_per_gram': 1500000, 'tanggal_harga_emas': end.isoformat(),
    'sumber_harga_emas': 'ilustrasi, bukan harga pasar',
    'aset': [{'id': 'A1', 'nama': 'Simpanan', 'jenis': 'uang', 'tujuan': 'simpanan',
              'nilai_rupiah': 170000000, 'tanggal_mulai_milik': '2025-01-01',
              'kepemilikan_penuh': True}],
    'riwayat': {'jenis_bukti': 'minimum_harian_terverifikasi', 'unit': 'rupiah',
        'catatan': [{'tanggal': (start + timedelta(days=i)).isoformat(),
                     'minimum_basis': 170000000, 'maksimum_harga_emas': 1500000}
                    for i in range((end - start).days + 1)]}}
print(calculate_zakat_mal(data))
```

Cuplikan output aktual: `status=SUCCESS`, `basis_zakat=170000000`, `nisab_rupiah=127500000`, `status_kewajiban=WAJIB_DALAM_CAKUPAN`, `nominal_zakat=4250000`, `aturan_aktif=['AS01', 'ZK01']`. Output lengkap memuat klasifikasi, rincian utang, ayat dan trace. Untuk perdagangan gunakan `jenis_konsultasi='zakat_perdagangan'`, `nama_usaha`, `tanggal_mulai_usaha`, daftar aset tujuan `kas_usaha`, `dijual_kembali`, `piutang_lancar` atau `operasional`, serta `utang` termasuk daftar kosong bila memang tidak ada; contoh lengkap dan jadwal angsuran tersedia pada `tests/test_zakat.py`.

Jalankan tes dengan `python -m unittest discover -s tests -p test_zakat.py -v`, `python -m unittest discover -s tests -p test_warisan.py -v`, dan `python -u tests/test_reasoning.py`. Hasil aktual, keterbatasan dan usulan aturan terdapat pada `hasil_uji/TEST_REPORT.md`.

Prototipe akademik untuk klasifikasi awal warisan, zakat harta pribadi, dan zakat perdagangan. Aturan fikih dan batas cakupan harus divalidasi pakar; sistem ini bukan fatwa atau perhitungan final.

## Arsitektur

OWL (`quran_kbr_keuangan_islam_swrl.owl`) adalah sumber kebenaran: RDF menyimpan kelas, properti, individu ayat, anotasi, dan **31 aturan SWRL**. `scripts/swrl_to_jena.py` membaca RDF List body/head dan membuat Jena Rules; Generic Rule Reasoner tidak mengeksekusi SWRL secara native. Fuseki 5.1.0 memuat ontologi ke memory model dan menyediakan model inferensi dengan forward RETE. SPARQL mengakses triple awal (*asserted*) dan kesimpulan (*inferred*). Satu aturan pendukung `jena/hierarchy.rules`, terpisah dari 31 hasil terjemahan, menerapkan `rdfs:subClassOf` untuk tipe individu secara berulang.

WR07 menyimpulkan `AnakLakiLakiAshabah`, yang menjadi premis WR08 untuk kasus yang sama. Hierarki memungkinkan `KasusZakatPribadi` dan `KasusZakatPerdagangan` menjadi `KasusZakat`, premis ZK01. Ini bukan implementasi seluruh OWL DL atau SWRL.

### Ringkasan hasil analisis OWL

Baseline lama: 859 triple, 35 kelas, 6 object property, 31 datatype property, 3 annotation property, 9 individu ayat dan 18 `swrl:Imp`. OWL saat ini: **1.696 triple, 45 kelas, 6 object property, 36 datatype property, 3 annotation property dan 31 SWRL rule**. Backup baseline ada di `quran_kbr_keuangan_islam_swrl.backup.owl`. Body/head dan argumen built-in menggunakan RDF List. Typed literal aturan menggunakan `xsd:string`, `xsd:integer`, dan `xsd:boolean`; literal anotasi juga memiliki tag bahasa Indonesia.

Hierarki eksplisit meliputi `AhliWaris` dan `Pewaris` → `Orang`; `Barang`, `Emas`, `Piutang`, `Uang` → `Aset`; `KasusWarisDalamCakupan` → `KasusWarisan` → `KasusKonsultasi`; `KasusZakatPribadi` dan `KasusZakatPerdagangan` → `KasusZakat` → `KasusKonsultasi`. Kelas hasil aturan terhubung ke kode, ketentuan, dan satu atau lebih individu ayat melalui `kodeAturan`, `ketentuan`, dan `didukungOleh`.

Object property/domain/range: `alokasiAset` (AlokasiAset → Aset), `alokasiKepada` (AlokasiAset → AhliWaris), `memilikiAset` (KasusKonsultasi → Aset), `memilikiCalonAhliWaris` (KasusWarisan → AhliWaris), `memilikiPewaris` (KasusWarisan → Pewaris), dan `memilikiUtang` (KasusKonsultasi → Utang). Properti jumlah memiliki range `xsd:nonNegativeInteger`, status memiliki range `xsd:boolean`, nilai rupiah/rupiah sejenis `xsd:decimal`, tanggal `xsd:date`, dan teks `xsd:string`; range tidak otomatis memvalidasi input pada konfigurasi ini.

Atom aktual adalah class, data property, dan built-in (`greaterThan`, `greaterThanOrEqual`, `equal`); translator juga menerima individual property atom. Dokumentasi Jena memetakan perbandingan ke `greaterThan`, `ge`, dan `equal`. Aturan yang gagal atau struktur list rusak menyebabkan translator berhenti, bukan dilewati.

## File

* `requirements.txt`: dependensi RDFLib, kalender, OR-Tools, FastAPI dan pengujian API.
* `scripts/swrl_to_jena.py`: validasi dan penerjemahan atom SWRL ke `jena/reasoning.rules`.
* `jena/config.ttl`: service, basis in-memory dan inference model.
* `jena/hierarchy.rules`: satu aturan pendukung pewarisan kelas.
* `docker-compose.yml`: Fuseki lokal; `stain/jena-fuseki:5.1.0` adalah image komunitas berdasarkan rilisan Apache, bukan image resmi ASF.
* `queries/*.rq`: contoh query terikat pada satu URI kasus; ganti `kbr:Kasus001`.
* `tests/test_reasoning.py`: pengujian HTTP Fuseki dan pembersihan data uji.
* `engine/jena_service.py`: koneksi SPARQL dan pembersihan fakta kasus ber-UUID.
* `engine/warisan.py`: validasi, RDF dan perhitungan waris terbatas berdasarkan inferensi Jena.
* `tests/test_warisan.py`: unit dan integrasi modul waris.
* `hasil_uji/TEST_REPORT.md`: hasil integrasi dan bukti query aktual.

## Hasil pengujian integrasi

Pengujian terbaru terhadap Fuseki Compose menghasilkan **41/41 PASS untuk suite warisan** dan **31/31 PASS regression Jena**. Expected dan actual serta bukti SPARQL dicatat di `hasil_uji/TEST_REPORT.md`. Pengujian menggunakan SPARQL Update dan Query pada Fuseki, bukan mesin inferensi Python.

Test runner menampilkan waktu, expected, dan actual untuk setiap kasus; setiap HTTP request memiliki timeout 30 detik. Timeout atau kegagalan komunikasi dicatat sebagai FAIL dan menghasilkan exit code nonzero.

## Menjalankan

Di PowerShell dari direktori ini:

```powershell
python -m pip install -r requirements.txt
python scripts/swrl_to_jena.py
docker compose up -d
docker compose logs fuseki
python tests/test_reasoning.py
```

Compose memakai nama proyek `hikmah-ekonomi`, tanpa nama container tetap, dan membatasi port ke localhost. Pada konfigurasi default: UI `http://localhost:3032`, query `http://localhost:3032/hikmah/query`, update `http://localhost:3032/hikmah/update`. Port 3030 dan 3031 digunakan container lain pada lingkungan pengujian. Update memerlukan HTTP Basic dengan pengguna `admin` dan password lokal default `hikmah-local-only`; untuk mengganti, tetapkan `$env:FUSEKI_ADMIN_PASSWORD='password-lokal'` **sebelum** menjalankan Compose dan test. Jangan gunakan default untuk layanan publik.

Untuk memilih port host bebas lain, tetapkan misalnya `$env:FUSEKI_HOST_PORT='3031'` sebelum `docker compose up -d` dan `$env:FUSEKI_URL='http://127.0.0.1:3031/hikmah'` sebelum test; jika tidak diatur, test menggunakan `http://127.0.0.1:3032/hikmah`. IPv4 eksplisit menghindari keterlambatan resolusi `localhost` yang teramati pada lingkungan Windows pengujian. Periksa `docker ps -a` dan jangan mengubah container milik proyek lain. Model data tidak persisten: fakta hilang ketika container dibuat ulang.

## Fakta dan query

Contoh SPARQL Update setelah autentikasi admin:

```sparql
PREFIX kbr: <http://kbr.quran.expert/ontology#>
INSERT DATA {
  kbr:Kasus001 a kbr:KasusZakatPribadi ;
    kbr:kepemilikanPenuh true ; kbr:nisabTerpenuhi true ; kbr:haulTerpenuhi true ;
    kbr:memilikiAset kbr:Aset001 .
  kbr:Aset001 a kbr:Uang ; kbr:namaAset "Tabungan" ;
    kbr:tujuanKepemilikan "simpanan" ; kbr:nilaiRupiah 100000000 .
}
```

Nilai tiga status zakat pada contoh adalah fakta evaluasi yang disiapkan untuk pengujian, bukan jawaban hukum yang harus diminta dari pengguna. Aplikasi masa depan harus mengevaluasi nisab dan haul berdasarkan data yang relevan. Query `queries/zakat_mal.rq` mengambil anotasi dan dalil pada kasus maupun aset melalui `memilikiAset`. Untuk membersihkan, hapus triple asserted dengan `DELETE DATA` atau `DELETE WHERE` pada URI yang dipilih. Update melalui inference model menyebabkan deductions dihitung ulang; jangan mengubah base model di belakang inference model karena cache dapat menjadi tidak konsisten.

Pada uji nyata Jena, fakta kasus pribadi dengan ketiga status `true` menghasilkan `KasusZakat` dan `ZakatWajibDalamCakupan`; setelah `nisabTerpenuhi true` dihapus, ASK untuk kewajiban menghasilkan `false`. `false` pada ASK berarti triple tidak ditemukan, **bukan** kesimpulan bahwa zakat tidak wajib.

Contoh hasil aktual `queries/zakat_mal.rq` untuk kasus di atas (kolom teks ayat disingkat):

| Subjek | Kode aturan | Kode ayat |
| --- | --- | --- |
| `kbr:Aset001` | AS01 | 2:43 |
| `kbr:Aset001` | AS01 | 9:103 |
| `kbr:Kasus001` | ZK01 | 2:43 |
| `kbr:Kasus001` | ZK01 | 9:103 |

**Keamanan dan pemisahan:** file OWL tidak diubah. Secara logis asserted kasus, ontologi, dan inferensi berbeda, tetapi dalam prototipe ini ontologi dan fakta asserted berbagi base graph; endpoint update admin secara teknis dapat mengubah triple ontologi dalam memori. Jangan menjalankan update sembarangan, dan jangan menganggap ini isolasi atau kontrol akses produksi. Kembalikan ontologi dengan membuat ulang container; ini juga menghapus seluruh kasus.

## Cakupan dan keterbatasan

`KasusWarisDalamCakupan` hanya diberikan setelah validasi aplikasi: keluarga inti, saudara hanya untuk penghalang yang diimplementasikan, tidak ada ahli waris relevan lain, sengketa, penghalang personal, atau wasiat yang belum diselesaikan. OWL tidak mengotomatisasi validasi tersebut. Nol eksplisit berbeda dari fakta tidak diketahui; ketiadaan inferensi bukan negasi. Ketiadaan penghalang tidak membuktikan hak waris. Mode lanjutan menghitung radd, aul dan residu ayah **hanya** pada subset yang diuji; zakat dan CSP kini diimplementasikan dengan batas di atas.

## Modul warisan dan audit pengetahuan

### Implementasi lanjutan — status aktual

Gunakan `calculate_inheritance(data, extended=True)` untuk fitur baru. **Default `extended=False` sengaja mempertahankan kontrak lama**, sesuai pilihan pengguna ketika test lama yang mengharapkan `OUT_OF_SCOPE` ternyata bertentangan dengan F05 baru. Kedua mode mewajibkan `jumlah_saudara_kandung`, `jumlah_saudara_seayah`, dan `jumlah_saudara_seibu` secara eksplisit; nilai hilang/null adalah `INCOMPLETE_DATA`. Jumlah ini menyatakan orang yang diketahui relevan dari masing-masing kategori tanpa dihitung ganda; orang yang tidak memenuhi syarat kewarisan tidak otomatis sama dengan orang yang terhalang oleh ahli waris lain. Karena pengaruh dan status jenis saudara selain kandung belum tervalidasi, aplikasi menolak saudara seayah/seibu nonnol; mode lanjutan juga menolak semua saudara nonnol bila tidak ada anak laki-laki. Jangan menyimpulkan hak mereka dari ketiadaan inferensi.

OWL aktif memuat 18 aturan lama dan **13 tambahan**: WR11A, WR11B, WR12, WR13, WR14, WR15A–E, WR16A/B, WR17. **WR11C ditunda**, sehingga tidak dipaksakan menjadi 32. WR11B dan WR16A/B hanya untuk saudara relevan = 0. WR13 dapat membuktikan penghalang oleh ayah pada fakta yang memenuhi cakupan, tetapi aplikasi tetap menolak konfigurasi tanpa anak laki-laki yang memiliki saudara karena pengaruhnya terhadap bagian ibu belum tervalidasi. Ibu sebagai satu-satunya ahli waris, saudara yang berpotensi berhak, ahli waris di luar keluarga inti, serta sengketa tetap `OUT_OF_SCOPE`.

Kebijakan radd yang dipilih adalah Sunni klasik: pasangan tetap menerima bagian tetap, **tidak** menerima tambahan radd; sisa dialokasikan proporsional hanya kepada ibu/anak perempuan yang disimpulkan sebagai penerima oleh Jena. KHI Pasal 193 mempunyai penafsiran berbeda mengenai pasangan; implementasi ini tidak menyatakan diri sebagai satu-satunya hukum Indonesia. Tidak ada mode KHI tambahan.

**Two-stage inference:** tahap 1 mengirim fakta input dan meminta kelas bagian awal, ashabah dan penghalang ke Jena. Python menghitung jumlah bagian awal menggunakan `Fraction` dan mengirim pembilang/penyebut serta status snapshot; Jena kemudian menyimpulkan `AulLayak`, `RaddLayak`, dan penerima radd pada tahap 2. Python melakukan operasi matematis hanya berdasarkan kelas tersebut. `TidakAdaAshabahTercakup` disimpulkan dari fakta keluarga eksplisit dalam subset tertutup, bukan dari ketiadaan triple. Perubahan nilai fakta kasus antara tahap diperiksa dan menghasilkan `INFERENCE_CONFLICT`; ini **bukan transaksi atomik atau kontrol akses produksi** terhadap klien lain. Gunakan UUID baru untuk setiap konsultasi; pembersihan dilakukan pada `finally`.

Hasil F05 aktual menggunakan `extended=True`: harta bersih Rp120.000.000, satu istri Rp15.000.000, satu anak perempuan Rp105.000.000, metode `radd`; Jena menghasilkan WR01, WR09, WR15 dan WR17. F07: total bagian awal 15/12; metode `aul`; suami Rp30 juta, ayah Rp20 juta, ibu Rp20 juta dan dua anak perempuan Rp80 juta kolektif. Hasil memuat `bagian_awal`, `bagian_total`, rincian pembulatan, metadata ayat, dan trace aplikasi; kelas `kodeAturan` WR11/WR15/WR16 adalah **kode kelompok**, bukan bukti varian rule yang firing.

Contoh input F05 yang sesuai hasil tersebut:

```python
from engine.warisan import calculate_inheritance
f05 = {
  'jenis_kelamin_pewaris': 'laki_laki',
  'aset': [{'nama': 'Tabungan', 'jenis': 'uang', 'nilai_rupiah': 120000000}],
  'utang': [], 'biaya_jenazah': 0, 'kewajiban_lain_terverifikasi': 0,
  'aset_milik_pewaris_terverifikasi': True,
  'keluarga': {'jumlah_istri': 1, 'jumlah_suami': 0,
    'jumlah_anak_laki_laki': 0, 'jumlah_anak_perempuan': 1,
    'ayah_hidup': False, 'ibu_hidup': False,
    'jumlah_saudara_kandung': 0, 'jumlah_saudara_seayah': 0, 'jumlah_saudara_seibu': 0},
  'ada_ahli_waris_lain': False, 'ada_sengketa_atau_kondisi_khusus': False,
}
print(calculate_inheritance(f05, extended=True))
```

Pada output aktual, `status` adalah `SUCCESS`, `metode_pembagian` adalah `radd`, `total_distribusi` 120000000, `sisa_harta` 0, serta `pembagian` mencantumkan bagian akhir istri `1/8` dan anak perempuan `7/8`. Keluaran lengkap juga memuat `inferensi` dan ayat dari SPARQL.

ROBOT 1.9.8/OWLAPI mengukur **375 aksioma**, termasuk 31 `Rule` menurut `axiom_type_count`, di bawah batas 500; 131 logical axioms adalah metrik terpisah. OWL 2 DL **belum valid**: tiga `UseOfUndeclaredDatatype` untuk `xsd:date` masih dilaporkan. Migrasi ke `xsd:dateTime` ditunda karena tanggal hari saja berbeda semantiknya dari tanggal-waktu, dan tidak akan dipaksakan atau disembunyikan dengan deklarasi datatype. Validitas struktur RDF dan penerjemahan 31 SWRL terverifikasi secara terpisah dari profil OWL DL dan pengujian Fuseki. OWL lama disimpan sebagai satu backup; SHA-256 lama `EC06D598B1504A67E4A5841EDC5B5997F311940D4095F1F59943148B0C9B6746`, baru `63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7`. Pengetahuan zakat tidak ditambah atau dihapus; 18 aturan lama diterjemahkan identik.

Kerangka kerja prototipe adalah faraid Sunni berbasis bagian awal pada OWL, QS An-Nisa [4:7](https://quran.com/4/7), [4:11](https://quran.com/4/11), [4:12](https://quran.com/4/12), [4:176](https://quran.com/4/176), dengan pembagian sisa setelah bagian tetap sebagaimana [Sahih al-Bukhari 6732](https://sunnah.com/bukhari:6732). Rasio 2:1 untuk anak mengikuti QS 4:11 dan rujukan KHI Pasal 176; rujukan peraturan Indonesia adalah [Inpres No. 1 Tahun 1991 tentang Penyebarluasan Kompilasi Hukum Islam](https://peraturan.bpk.go.id/Details/293351/inpres-no-1-tahun-1991-penyebarluasan-kompilasi-hukum-islam). KHI dan pendapat fikih yang berbeda belum dievaluasi menyeluruh. Ini bukan penetapan hukum, fatwa, atau hasil yang telah divalidasi pakar.

Audit langsung terhadap `swrl:Imp` dalam OWL:

| Rule | Premis tambahan selain kelas cakupan | Kelas inferensi |
| --- | --- | --- |
| WR01 / WR02 | istri > 0 dan jumlah anak > 0 / = 0 | `BagianIstriSeperdelapan` / `BagianIstriSeperempat` |
| WR03 / WR04 | suami > 0 dan jumlah anak > 0 / = 0 | `BagianSuamiSeperempat` / `BagianSuamiSetengah` |
| WR05 / WR06 | ibu / ayah hidup dan jumlah anak > 0 | `BagianIbuSeperenam` / `BagianDasarAyahSeperenam` |
| WR07 | anak laki-laki > 0 | `AnakLakiLakiAshabah` |
| WR08 | hasil WR07 dan saudara kandung > 0 | `SaudaraKandungTerhalangOlehAnakLakiLaki` |
| WR09 / WR10 | anak laki-laki = 0; anak perempuan = 1 / ≥ 2 | `BagianAnakPerempuanTunggal` / `BagianAnakPerempuanDuaPertiga` |

| Kombinasi atau pengetahuan | Status audit | Pembatasan |
| --- | --- | --- |
| Anak laki-laki, mungkin anak perempuan, pasangan, ayah/ibu, dan saudara | SUPPORTED | Hanya bila tidak ada ahli waris lain/kondisi khusus dan seluruh input telah diverifikasi; WR07/WR08 harus ditemukan. |
| Anak laki-laki dan perempuan | SUPPORTED | Sisa setelah furudh dibagi dengan bobot 2:1, berdasarkan WR07 dan ketentuan anotasinya. |
| Beberapa istri dengan anak laki-laki | SUPPORTED | WR01 adalah bagian kolektif; dibagi rata sebelum pembulatan. |
| Ayah dan ibu tanpa anak; ayah ashabah | UNSUPPORTED | Belum ada kesimpulan residu/ibu tanpa anak; `OUT_OF_SCOPE`. |
| Ayah bersama anak perempuan tanpa anak laki-laki | PARTIALLY_SUPPORTED | WR06/WR09/WR10 hanya bagian awal, residu ayah belum ada; ditolak. |
| Saudara kandung | PARTIALLY_SUPPORTED | WR08 hanya ketika ada anak laki-laki; hak saudara pada kondisi lain belum dimodelkan. |
| Aul | PARTIALLY_SUPPORTED | Fungsi proporsional diuji secara matematika saja; kelayakan fikih belum dimodelkan dan tidak otomatis diterapkan. |
| Radd atau tanpa ashabah | UNSUPPORTED | Kelayakan radd dan perlakuan pasangan belum dimodelkan; ditolak. |
| Tanpa ahli waris didukung atau ada ahli waris lain | UNSUPPORTED | Ditolak; ketiadaan inferensi bukan bukti penghalang. |
| Gharrawain/umariyatain atau kondisi khusus lain | UNSUPPORTED | Belum diaudit sebagai aturan yang dapat dieksekusi; ditolak. |

### Audit sebelum implementasi

Tabel berikut merekam usulan awal; implementasi setelah persetujuan dijelaskan dalam bagian **Implementasi lanjutan**. Khusus WR11C dan kondisi saudara tanpa anak laki-laki tetap ditunda karena belum divalidasi pakar. Aksioma OWL tidak disamakan dengan RDF triple.

| Usulan | Premis → kesimpulan yang perlu dimodelkan | Sumber dan dampak |
| --- | --- | --- |
| `WR11_IbuTanpaAnak` | kelas cakupan, ibu hidup, anak 0, kondisi saudara/pasangan khusus tervalidasi → kelas bagian ibu sesuai kondisi | QS 4:11; perlu fakta dan pengujian kondisi saudara dan umariyatain. |
| `WR12_AyahAshabah` | ayah hidup, anak laki-laki 0, kondisi ahli waris lain tervalidasi → ayah penerima sisa | QS 4:11 dan hadis Bukhari 6732; perlu membedakan ayah tanpa anak dan bersama anak perempuan serta bagian tetapnya. |
| `WR13_SaudaraBerhak` | saudara ada dan seluruh penghalang relevan diketahui tidak ada → kelas hak saudara sesuai jenis/jumlah | QS 4:176; skema saat ini hanya jumlah saudara campuran sehingga perlu model jenis kelamin dan penghalang tambahan. |
| `WR14_AulEligibility` | bagian tetap dan seluruh ahli waris teridentifikasi, kondisi fikih aul tervalidasi → kelas kelayakan aul | KHI Pasal 192; perlu desain representasi total serta kebijakan penerapan; fungsi matematika saja bukan aturan kelayakan. |
| `WR15_RaddEligibility` | tidak ada ashabah yang relevan, sisa dan ahli waris radd diketahui → kelas kelayakan/penerima radd | Perbedaan penafsiran KHI Pasal 193 dan fikih klasik tentang pasangan harus diputuskan secara eksplisit. |
| `WR16_Umariyatain` | kondisi pasangan dan kedua orang tua tanpa anak tervalidasi → kelas penanganan kasus khusus | QS 4:11–12 dan referensi faraid yang disepakati pakar; perlu pengujian yurisdiksi dan konflik terhadap aturan umum. |

### Audit rinci WR11–WR16 — spesifikasi historis

**Status:** pengguna telah menyetujui kebijakan Sunni klasik yang mengecualikan pasangan dari radd. Tiga belas varian telah diimplementasikan dan diuji; WR11C ditunda. Teks SWRL di bawah adalah **spesifikasi audit awal**, bukan representasi pasti file aktif: WR11B dan WR16A/B dalam OWL aktif mensyaratkan saudara relevan tepat nol, bukan kurang dari dua. Pengaruh saudara tanpa anak laki-laki tetap di luar cakupan. WR01–WR10 tetap seperti adanya. KHI Pasal 178(2) mendukung formulasi umariyatain; Pasal 193 tidak menyebut pengecualian pasangan secara eksplisit, dan [penelitian UIN Antasari](https://idr.uin-antasari.ac.id/28746/3/ABSTRAK.pdf) serta [studi penafsiran hakim UIN Sunan Kalijaga](https://digilib.uin-suka.ac.id/id/eprint/34354/) menunjukkan penafsiran yang berbeda. Kebijakan prototipe bukan satu-satunya ketentuan yang berlaku di Indonesia. Ayah tanpa anak juga harus dibaca dengan konteks [KHI Pasal 177 dan penjelasan SEMA 2/1994](http://etheses.uin-malang.ac.id/1595/11/07210048_Lampiran.pdf), bukan dipatok 1/3 pada semua kasus.

**Sumber:** QS [4:7](https://quran.com/4/7), [4:11](https://quran.com/4/11), [4:12](https://quran.com/4/12), [4:176](https://quran.com/4/176); [Sahih al-Bukhari 6732](https://sunnah.com/bukhari:6732); [Inpres 1/1991 di JDIH BPK](https://peraturan.bpk.go.id/Details/293351/inpres-no-1-tahun-1991-penyebarluasan-kompilasi-hukum-islam) adalah naskah Inpres dua halaman, bukan bukti tersendiri isi seluruh KHI; teks KHI Pasal 176–178 dan 192–193 dapat diperiksa pada [salinan KHI](https://dn790005.ca.archive.org/0/items/khibab-123/KHIbab123.pdf), yang perlu dibandingkan dengan salinan resmi instansi terkait. Praktik ahli dan yurisdiksi tetap harus diperiksa. Perbedaan tentang keberadaan saudara yang mengurangi bagian ibu meski terhalang ayah juga harus divalidasi pakar sebelum digunakan.

#### Kontrak input, snapshot, dan kelas baru

Nama di bawah memakai prefix `kbr: <http://kbr.quran.expert/ontology#>` dan `swrlb: <http://www.w3.org/2003/11/swrlb#>`. `C(?x)` di penjelasan berarti `kbr:KasusWarisDalamCakupan(?x)`. Pada sintaks di bawah setiap atom ditulis lengkap; nomor berakhiran A/B adalah **rule terpisah**, bukan operator OR SWRL.

1. Input baru **fakta**, bukan status hukum dari pengguna: jumlah saudara kandung, seayah dan seibu yang relevan pada saat pewaris wafat, masing-masing eksplisit nol bila memang tidak ada. Python menjumlahkannya tanpa menghitung orang dua kali menjadi properti baru `kbr:jumlahSaudaraRelevanIbu` (`xsd:nonNegativeInteger`); definisi apakah saudara yang terhalang tetap dihitung harus ditetapkan pakar. Status hidup ayah/ibu, jumlah suami/istri, anak laki-laki/perempuan, ahli waris lain, kondisi penghalang dan sengketa harus lengkap. `jumlahSaudaraKandung` lama tetap tidak dapat mengidentifikasi jenis kelamin saudara. Bila status orang lain, jenis saudara, hak personal, cucu/kakek/nenek atau kondisi khusus tidak lengkap: **jangan terbitkan fakta cakupan**, kembalikan `INCOMPLETE_DATA` atau `OUT_OF_SCOPE`.
2. Properti baru `kbr:faktaKeluargaLengkap` (`xsd:boolean`) diset `true` **oleh validator**, bukan dari jawaban kesimpulan hukum pengguna, hanya setelah semua field faktual dan keterbatasan subset dipastikan. Ini adalah *closed case snapshot* terbatas, bukan klaim closed-world untuk seluruh OWL. Kelas cakupan lama juga harus diperluas dokumentasinya setelah izin; engine saat ini menolak semua kasus tanpa anak laki-laki dan harus direvisi nanti.
3. Untuk tahap kedua, Python **hanya menjumlahkan** `Fraction` bagian awal yang benar-benar disimpulkan Jena, memeriksa tidak ada konflik serta memastikan tiap anggota yang ada telah diidentifikasi, lalu menulis bilangan bulat eksak `kbr:pembilangBagianTetap`, `kbr:penyebutBagianTetap` (positif, `xsd:nonNegativeInteger`) dan `kbr:bagianTetapSelesai true`. Python tidak menentukan `AulLayak`, `RaddLayak`, atau penerima radd. Bagian ibu sepertiga sisa pasangan terlebih dahulu diterjemahkan secara matematis berdasarkan kelas WR16 dan kelas pasangan hasil Jena, bukan memilih hak berdasarkan input mentah. Bila validasi kelengkapan atau hasil inferensi gagal: jangan tulis snapshot tahap kedua.
4. Gunakan URI kasus UUID **baru untuk setiap revisi**; tahap satu dan dua hanya untuk snapshot yang tidak berubah. Jangan menambahkan nilai jumlah/rasio baru pada URI lama. Jika input berubah, hapus seluruh fakta kasus lama melalui model inferensi, verifikasi bersih, dan ulangi dari awal. SWRL monotonik; bila premis yang saling bertentangan dimasukkan sekaligus, beberapa kesimpulan tetap mungkin muncul. Validator dan pemeriksaan konflik harus menghentikan distribusi, bukan mengandalkan urutan rule atau asumsi functional property untuk menghapus kesimpulan.

Kelas baru yang diusulkan: `BagianIbuSepertiga`, `BagianIbuSeperenamTanpaAnak`, `IbuSepertigaSisaSuami`, `IbuSepertigaSisaIstri`, `AyahPenerimaSisa`, `SaudaraKandungTerhalangOlehAyah`, `TidakAdaAshabahTercakup`, `AulLayak`, `RaddLayak`, `PenerimaRaddIbu`, `PenerimaRaddAnakPerempuan`. Tambahkan domain/range dan anotasi dalil/ketentuan setelah persetujuan. Data property baru berjumlah lima: `jumlahSaudaraRelevanIbu`, `faktaKeluargaLengkap`, `pembilangBagianTetap`, `penyebutBagianTetap`, `bagianTetapSelesai`. Aturan ini memanfaatkan properti lama dan boolean `ayahHidup`/`ibuHidup` eksplisit; bukan negation-as-failure.

#### Sintaks SWRL lengkap yang diusulkan

Literal `0`, `1`, `2` adalah `xsd:integer` dan `true`/`false` adalah `xsd:boolean`. `swrlb:greaterThan(2, ?s)` berarti `?s < 2`; menggunakan operator yang sudah didukung translator. SWRL hanya menentukan kelas; tidak menghitung nominal. Untuk seluruh aturan, `KasusWarisDalamCakupan` dan `faktaKeluargaLengkap true` diwajibkan secara eksplisit; **tidak ada inferensi yang boleh diassert sebagai fakta awal**.

**WR11A — ibu 1/3 tanpa anak, ayah dan saudara relevan tidak ada**. Positif: ibu saja; negatif: anak > 0 atau `ayahHidup` belum diketahui. Kelas baru `BagianIbuSepertiga`; sumber QS 4:11 dan KHI 178(1). Tidak konflik WR05 karena anak = 0. Kasus hak saudara lain tidak dicakup.

```text
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:ibuHidup(?x, true) ^ kbr:ayahHidup(?x, false) ^
kbr:jumlahAnak(?x, ?n) ^ swrlb:equal(?n, 0) ^
kbr:jumlahSaudaraRelevanIbu(?x, ?s) ^ swrlb:equal(?s, 0)
 -> kbr:BagianIbuSepertiga(?x)
```

**WR11B — ibu 1/3, ayah ada dan tidak ada pasangan**. Positif: ayah+ibu tanpa anak, saudara 0 atau 1; negatif: pasangan ada atau saudara ≥2. Kelas dan sumber sama dengan WR11A. Tidak tumpang tindih WR16, karena kedua jumlah pasangan harus nol.

```text
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:ibuHidup(?x, true) ^ kbr:ayahHidup(?x, true) ^
kbr:jumlahAnak(?x, ?n) ^ swrlb:equal(?n, 0) ^
kbr:jumlahSuami(?x, ?u) ^ swrlb:equal(?u, 0) ^
kbr:jumlahIstri(?x, ?i) ^ swrlb:equal(?i, 0) ^
kbr:jumlahSaudaraRelevanIbu(?x, ?s) ^ swrlb:greaterThan(2, ?s)
 -> kbr:BagianIbuSepertiga(?x)
```

**WR11C — ibu 1/6 tanpa anak dengan ≥2 saudara relevan dan ayah hidup**. Positif: ibu+ayah+dua saudara; negatif: hanya satu saudara atau jumlah belum diketahui. Kelas baru `BagianIbuSeperenamTanpaAnak`; sumber QS 4:11 dan KHI 178(1). WR05 tidak aktif karena anak = 0; benturan prioritas dengan WR16 dicegah batas saudara eksplisit. Pengaruh saudara terhalang dan penerapan ketika pasangan ada masih memerlukan persetujuan pakar.

```text
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:ibuHidup(?x, true) ^ kbr:ayahHidup(?x, true) ^
kbr:jumlahAnak(?x, ?n) ^ swrlb:equal(?n, 0) ^
kbr:jumlahSaudaraRelevanIbu(?x, ?s) ^ swrlb:greaterThanOrEqual(?s, 2)
 -> kbr:BagianIbuSeperenamTanpaAnak(?x)
```

**WR12 — ayah ashabah**. Positif: ayah tanpa anak laki-laki, dengan atau tanpa anak perempuan; negatif: ayah tidak hidup atau anak laki-laki > 0. Kelas baru `AyahPenerimaSisa`; sumber QS 4:11, hadis Bukhari 6732, KHI 177 dan SEMA di atas. Bersama anak perempuan, WR06 tetap menyatakan 1/6 awal: **keduanya komplementer**, bukan dua bagian tetap. Jika aul, sisa dapat nol; kelas hak sisa bukan jaminan nominal positif.

```text
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:ayahHidup(?x, true) ^ kbr:jumlahAnakLakiLaki(?x, ?l) ^ swrlb:equal(?l, 0)
 -> kbr:AyahPenerimaSisa(?x)
```

**WR13 — penghalang saudara kandung oleh ayah**. Positif: ayah hidup dan saudara kandung 2; negatif: ayah false atau jumlah saudara 0/missing. Kelas baru `SaudaraKandungTerhalangOlehAyah`; dasar pilihan Sunni klasik dan QS 4:176, interpretasi kalalah serta hadis Bukhari 6732. WR08 bisa sekaligus muncul bila juga ada anak laki-laki: keduanya adalah **alasan berbeda** untuk penghalang, bukan dua orang terhalang atau konflik. Aturan ini tidak menentukan hak saudara bila ayah dan anak laki-laki tidak ada; kasus tersebut tetap di luar cakupan.

```text
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:ayahHidup(?x, true) ^ kbr:jumlahSaudaraKandung(?x, ?s) ^ swrlb:greaterThan(?s, 0)
 -> kbr:SaudaraKandungTerhalangOlehAyah(?x)
```

**WR16A/WR16B — umariyatain dengan suami/istri**. Positif: suami atau istri bersama ayah+ibu, tanpa anak, saudara relevan 0 atau 1; negatif: anak ada, salah satu orang tua false, saudara ≥2 atau pasangan belum diketahui. Kelas baru masing-masing `IbuSepertigaSisaSuami` dan `IbuSepertigaSisaIstri`; QS 4:11–12, KHI 178(2) dan [kajian contoh umariyatain](https://journal.insyaka.ac.id/index.php/AF/article/download/605/612/1976). Bagian ibu secara matematis masing-masing 1/6 dan 1/4 harta; WR03/04 atau WR01/02 memberi bagian pasangan, WR12 memberi hak sisa ayah. WR11B dikecualikan dengan syarat pasangan nol, WR11C dengan saudara ≥2. Pastikan pasangan yang sah tidak bisa suami dan istri sekaligus.

```text
WR16A:
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:ayahHidup(?x, true) ^ kbr:ibuHidup(?x, true) ^
kbr:jumlahAnak(?x, ?n) ^ swrlb:equal(?n, 0) ^
kbr:jumlahSuami(?x, ?u) ^ swrlb:equal(?u, 1) ^
kbr:jumlahIstri(?x, ?i) ^ swrlb:equal(?i, 0) ^
kbr:jumlahSaudaraRelevanIbu(?x, ?s) ^ swrlb:greaterThan(2, ?s)
 -> kbr:IbuSepertigaSisaSuami(?x)

WR16B:
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:ayahHidup(?x, true) ^ kbr:ibuHidup(?x, true) ^
kbr:jumlahAnak(?x, ?n) ^ swrlb:equal(?n, 0) ^
kbr:jumlahSuami(?x, ?u) ^ swrlb:equal(?u, 0) ^
kbr:jumlahIstri(?x, ?i) ^ swrlb:greaterThan(?i, 0) ^
kbr:jumlahSaudaraRelevanIbu(?x, ?s) ^ swrlb:greaterThan(2, ?s)
 -> kbr:IbuSepertigaSisaIstri(?x)
```

**WR17 — tidak ada ashabah pada subset yang tertutup**, aturan tambahan karena WR11–WR16 tidak bisa membuktikan ketiadaan ashabah hanya dari tidak ditemukannya inferensi. Positif: anak perempuan saja, semua jumlah dan ayah diketahui; negatif: ayah hidup, anak laki-laki ada, ada saudara relevan, atau salah satu fakta missing. Kelas baru `TidakAdaAshabahTercakup`; dasar pembatasan eksplisit subset, QS 4:11 dan hadis Bukhari 6732. Ini tidak menggeneralisasi semua kemungkinan ahli waris; keluarga lain ditolak sebelum memasukkan kelas cakupan.

```text
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:ayahHidup(?x, false) ^ kbr:jumlahAnakLakiLaki(?x, ?l) ^ swrlb:equal(?l, 0) ^
kbr:jumlahSaudaraKandung(?x, ?s) ^ swrlb:equal(?s, 0) ^
kbr:jumlahSaudaraRelevanIbu(?x, ?r) ^ swrlb:equal(?r, 0)
 -> kbr:TidakAdaAshabahTercakup(?x)
```

**WR14 — kelayakan aul tahap dua**. Positif: suami, ayah, ibu, dua anak perempuan, total awal 15/12; negatif: total ≤1 atau snapshot belum siap. Kelas baru `AulLayak`; KHI 192 dan QS 4:11–12. Python menghitung total eksak; Jena yang menentukan kelayakan. WR12 dapat tetap menyatakan ayah sebagai pemilik potensi sisa, tetapi aul menghabiskan harta sehingga sisa ayah = 0; hak dasar ayah tetap disesuaikan. Penyesuaian adalah hasil baru terpisah, tidak menghapus atau menimpa kelas bagian awal WR01–WR10.

```text
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:bagianTetapSelesai(?x, true) ^ kbr:pembilangBagianTetap(?x, ?p) ^
kbr:penyebutBagianTetap(?x, ?q) ^ swrlb:greaterThan(?q, 0) ^ swrlb:greaterThan(?p, ?q)
 -> kbr:AulLayak(?x)
```

**WR15A–E — radd dan penerima dalam subset anak perempuan**. Positif: satu/dua anak perempuan tanpa ayah, anak laki-laki atau saudara; negatif: ayah hidup, ada saudara, total ≥1, missing fakta, atau hanya pasangan tanpa anak perempuan. Kelas baru `RaddLayak`, `PenerimaRaddAnakPerempuan`, `PenerimaRaddIbu`; sumber pilihan Sunni klasik, QS 4:11–12, hadis 6732 dan perbedaan [KHI 193](https://journal.uinsuna.ac.id/index.php/jeulame/article/view/1982). A/B merupakan dua cara Jena mengenali bagian anak perempuan; C/D/E menghasilkan **penerima**, bukan besaran akhir. Pasangan sengaja tidak punya rule penerima pada kebijakan klasik ini. Python hanya membagi sisa secara proporsional di antara kelas penerima yang sudah disimpulkan Jena; tanpa penerima yang terbukti tidak boleh `SUCCESS`.

```text
WR15A:
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:bagianTetapSelesai(?x, true) ^ kbr:TidakAdaAshabahTercakup(?x) ^
kbr:BagianAnakPerempuanTunggal(?x) ^ kbr:pembilangBagianTetap(?x, ?p) ^
kbr:penyebutBagianTetap(?x, ?q) ^ swrlb:greaterThan(?p, 0) ^ swrlb:greaterThan(?q, ?p)
 -> kbr:RaddLayak(?x)

WR15B:
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:bagianTetapSelesai(?x, true) ^ kbr:TidakAdaAshabahTercakup(?x) ^
kbr:BagianAnakPerempuanDuaPertiga(?x) ^ kbr:pembilangBagianTetap(?x, ?p) ^
kbr:penyebutBagianTetap(?x, ?q) ^ swrlb:greaterThan(?p, 0) ^ swrlb:greaterThan(?q, ?p)
 -> kbr:RaddLayak(?x)

WR15C:
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:RaddLayak(?x) ^ kbr:BagianIbuSeperenam(?x)
 -> kbr:PenerimaRaddIbu(?x)

WR15D:
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:RaddLayak(?x) ^ kbr:BagianAnakPerempuanTunggal(?x)
 -> kbr:PenerimaRaddAnakPerempuan(?x)

WR15E:
kbr:KasusWarisDalamCakupan(?x) ^ kbr:faktaKeluargaLengkap(?x, true) ^
kbr:RaddLayak(?x) ^ kbr:BagianAnakPerempuanDuaPertiga(?x)
 -> kbr:PenerimaRaddAnakPerempuan(?x)
```

#### Konflik, perubahan aplikasi, dan pembuktian

* **Ibu:** WR05, WR11A/B/C dan WR16 harus saling eksklusif menurut fakta eksplisit. Input ganda/bertentangan atau dua kelas bagian ibu memicu `INFERENCE_CONFLICT`; Jena tidak memprioritaskan salah satu. Kondisi umariyatain dengan dua saudara dan efek saudara terhalang memerlukan keputusan pakar.
* **Ayah:** WR06 dan WR12 boleh bersamaan; bagian dasar dan sisa harus menjadi dua komponen satu penerima. WR12 dan WR07 tidak boleh muncul bersama untuk snapshot konsisten. Bila aul, jangan membayar sisa sebelum koreksi bagian awal.
* **Anak perempuan:** WR09/WR10 mutually exclusive hanya pada data yang konsisten dan jumlah laki-laki nol; setelah radd/`aul`, bagian awal tetap tercatat, bukan diklaim sebagai bagian final. Untuk anak perempuan tanpa ayah tetapi dengan saudara kandung, potensi ashabah ma'al-ghair tidak dicakup dan harus ditolak.
* **Aul/radd:** `AulLayak` dan `RaddLayak` tak dapat sama-sama benar pada snapshot dengan satu total eksak; jika keduanya muncul, hentikan. `TidakAdaAshabahTercakup` bukan hasil dari ketidakhadiran WR07/WR12. Snapshot lama harus dihapus sebelum perubahan input agar kesimpulan lama tidak menetap.
* **Pasangan pada radd:** pengguna memilih rancangan klasik yang mempertahankan bagian awal pasangan dan membagi sisa hanya ke penerima nasab. KHI 193 memiliki interpretasi lain yang dapat memasukkan pasangan; pilihan prototipe belum divalidasi pakar. Tidak ada `PenerimaRaddPasangan`.
* **Ibu sebagai satu-satunya ahli waris:** WR11A hanya memberikan bagian awal ibu; WR15A/B mensyaratkan kelas bagian anak perempuan. Karena itu rancangan ini belum membuktikan penerima maupun kelayakan radd untuk ibu saja: kasus tersebut tetap `OUT_OF_SCOPE`, bukan otomatis mendapat seluruh harta.
* **Metadata:** beberapa rule alternatif dapat menghasilkan satu kelas; `kodeAturan` pada kelas bukan bukti varian firing. Gunakan kode kelompok WR15 untuk anotasi kelas atau model provenance terpisah; jangan mengklaim varian individual tanpa derivation logging. Translator saat ini harus diperluas untuk variabel/literal baru hanya bila diperlukan dan divalidasi semua 32 rules; service, pemetaan Fraction, scope, penanganan ayah ganda, metadata dan output conflict harus direvisi. Python tidak melakukan pemilihan hak hukum.

#### Matriks cakupan dan rancangan uji — belum dijalankan

Tabel ini menyimpan rancangan audit sebelum implementasi. Expected didasarkan pada kebijakan Sunni klasik dan masih memerlukan validasi pakar. Hasil aktual F01–F08 dalam mode lanjutan ada di `hasil_uji/TEST_REPORT.md`. `Sebelum`: semua baris tanpa anak laki-laki `OUT_OF_SCOPE`. `Sesudah`: hanya subset tanpa ahli waris lain, data lengkap, tanpa kondisi khusus, serta input baru; satuan nominal Rp juta.

| Kasus dan harta bersih | Sesudah usulan | Expected manual dan kondisi |
| --- | --- | --- |
| Satu anak perempuan; 120 | Calon didukung | WR09 awal 1/2; WR17, WR15A/D radd → anak 120. |
| Dua anak perempuan; 120 | Calon didukung | WR10 awal 2/3; WR17, WR15B/E radd → 60 masing-masing. |
| Istri + satu anak perempuan; 120 | Mode lanjutan, pilihan klasik disetujui | Istri 15, anak 105; penafsiran lain yang memasukkan pasangan menghasilkan 24/96 tetapi tidak diimplementasikan. |
| Ayah + satu anak perempuan; 120 | Calon didukung | WR06 dasar ayah 20 + WR12 sisa 40 = ayah 60; WR09 anak 60. |
| Ayah + ibu tanpa anak; 120 | Calon didukung | WR11B ibu 40; WR12 ayah 80. |
| Suami + ayah + ibu tanpa anak; 120 | Calon didukung | WR04 suami 60; WR16A ibu 20; WR12 ayah 40. |
| Istri + ayah + ibu tanpa anak; 120 | Calon didukung | WR02 istri 30; WR16B ibu 30; WR12 ayah 60. |
| Suami + ayah + ibu + dua anak perempuan; 150 | Calon didukung dengan aul | Awal 1/4 + 1/6 + 1/6 + 2/3 = 15/12; WR14 → suami 30, ayah 20, ibu 20, dua anak kolektif 80; ayah tidak menerima sisa. |
| Ibu + satu anak perempuan tanpa ayah/pasangan; 120 | Calon didukung dengan radd | Awal ibu 1/6, anak 1/2; WR17 + WR15 → ibu 30, anak 90. |
| Ayah + ibu + dua saudara kandung tanpa anak/pasangan; 120 | Bersyarat persetujuan pakar | WR11C ibu 20; WR12 ayah 100; WR13 saudara terhalang. Dampak saudara pada bagian ibu harus dikonfirmasi. |
| Saudara kandung tanpa ayah dan anak laki-laki | Tetap di luar cakupan | Jangan simpulkan hak/penghalang karena jenis saudara dan seluruh penghalang belum dimodelkan. |
| Jumlah anak/saudara/ayah null | Tetap tidak lengkap | Tidak assert `faktaKeluargaLengkap`; tidak ada hasil final. |
| Dua nilai bertentangan atau AulLayak dan RaddLayak | Error | Expected `INFERENCE_CONFLICT`; tidak memilih rule yang kebetulan firing lebih awal. |

Tambahkan uji setiap rule di atas dengan satu positif dan satu negatif, angka batas saudara 0/1/2, ayah+anak perempuan, dua istri, pasangan radd menurut kebijakan yang disetujui, totals 0/1/>1, satu total saja per snapshot, WR08+WR13, hapus/perbarui fakta, cross-case, URI dan cleanup, serta pengujian bahwa 53 test lama tetap lulus. Rancangan bukan bukti keberhasilan Jena sampai SWRL benar-benar dibuat dan diuji.

#### Ukuran ontologi dan batas 500

Baseline diukur tanpa mengubah OWL dengan **ROBOT 1.9.8 (OWLAPI)**: `robot measure --input quran_kbr_keuangan_islam_swrl.owl --metrics all --format tsv`. `axiom_count=302`, terdiri dari 84 Declaration, 79 AnnotationAssertion, 9 ClassAssertion, 27 DataPropertyAssertion, 31+31 domain/range data, 6+6 domain/range object, 11 SubClassOf dan **18 Rule**. `logical_axiom_count=121` adalah metrik terpisah; jumlah 302 menurut implementasi alat ini mencakup 18 rule SWRL. `ontology_anno_count=3` terpisah. Metrik ROBOT `rule_count=0` tidak konsisten dengan `axiom_type_count Rule=18`; gunakan rincian OWLAPI tersebut, bukan mengklaim nol SWRL. Jumlah RDF triple tetap 859, bukan jumlah aksioma.

ROBOT juga melaporkan `owl2_dl=false` dan tiga `UseOfUndeclaredDatatype` untuk `xsd:date`; ini temuan profil, bukan bukti bahwa konfigurasi Jena berhenti berfungsi. Tidak ada koreksi tanpa persetujuan. Estimasi desain di atas: **11 kelas, 5 data property, 14 SWRL rules baru**, dan sekitar **600–1.100 RDF triple tambahan** tergantung encoding list/metadata. Dengan deklarasi, domain/range, rule dan tiga anotasi per kelas, estimasi **360–420 aksioma total**; ini bukan hasil parser dan bukan jaminan <500. Setelah implementasi hanya dengan izin, ukur ulang dengan ROBOT/OWLAPI dan blokir rilis bila >500; jika estimasi terlampaui, sederhanakan desain bersama pemilik.

Pada audit ini hash OWL tetap `EC06D598B1504A67E4A5841EDC5B5997F311940D4095F1F59943148B0C9B6746`; uji lama dijalankan ulang **22/22 dan 31/31 PASS**, exit code 0. Rancangan di atas belum dijalankan sebagai rule.

### Penggunaan modul

`engine/jena_service.py` menangani HTTP/SPARQL dan pembersihan URI berbasis UUID. `engine/warisan.py` memvalidasi input dan cakupan, membuat RDF, mengambil inferensi Jena, lalu menggunakan `fractions.Fraction` dan integer rupiah. Pembagian istri adalah kolektif; ashabah dibagi dari **sisa** dengan rasio 2:1. Hijab berasal dari WR08 atau WR13, bukan negasi ketiadaan hak. Fungsi `adjust_aul` melakukan operasi matematika setelah Jena menyimpulkan kelayakan dalam mode lanjutan; radd diterapkan hanya kepada penerima yang disimpulkan Jena. Pembulatan nominal individual menggunakan largest remainder, dengan penyesuaian dicatat per anggota.

Contoh dapat dijalankan dengan Fuseki aktif:

```python
from engine.warisan import calculate_inheritance
data = {
    'jenis_kelamin_pewaris': 'laki_laki',
    'aset': [{'nama': 'Rumah', 'jenis': 'barang', 'nilai_rupiah': 300000000}],
    'utang': [{'nama': 'Utang', 'nominal': 15000000}],
    'biaya_jenazah': 5000000, 'kewajiban_lain_terverifikasi': 0,
    'aset_milik_pewaris_terverifikasi': True,
    'keluarga': {'jumlah_istri': 1, 'jumlah_suami': 0,
        'jumlah_anak_laki_laki': 2, 'jumlah_anak_perempuan': 1,
        'ayah_hidup': False, 'ibu_hidup': False, 'jumlah_saudara_kandung': 2,
        'jumlah_saudara_seayah': 0, 'jumlah_saudara_seibu': 0},
    'ada_ahli_waris_lain': False, 'ada_sengketa_atau_kondisi_khusus': False,
}
hasil = calculate_inheritance(data)
print(hasil)
# Untuk mengaktifkan subset lanjutan yang telah diuji:
hasil_lanjutan = calculate_inheritance(data, extended=True)
```

Konfirmasi `aset_milik_pewaris_terverifikasi` **wajib**: nilai setiap aset harus sudah merupakan bagian kepemilikan pewaris, bukan total harta bersama. Selain itu seluruh nol dan `false` harus diberikan eksplisit; kewajiban lain harus sudah diverifikasi secara terpisah. Nama aset dan utang yang sama dianggap duplikat sebagai pemeriksaan konservatif, bukan bukti identitas aset. Hasil aktual contoh: harta bersih Rp280.000.000; istri Rp35.000.000; dua anak laki-laki masing-masing Rp98.000.000; anak perempuan Rp49.000.000; saudara terhalang; aturan WR01, WR07, WR08. Output menyertakan referensi ayat langsung dari SPARQL serta rincian tiap anggota. `trace` adalah penjelasan aplikasi, **bukan** log urutan firing internal Jena.

Jalankan unit dan integrasi waris bersama dengan `python -m unittest discover -s tests -p test_warisan.py -v`; regression Jena lama dengan `python tests/test_reasoning.py`. Kedua suite memerlukan Fuseki aktif, kecuali unit `UnitWarisan` yang bisa dijalankan terpisah: `python -m unittest discover -s tests -p test_warisan.py -k UnitWarisan -v`. Kasus yang memerlukan pengetahuan di luar subset dikembalikan `OUT_OF_SCOPE` dan tidak menghasilkan angka final. Fakta sementara dihapus dalam `finally`; jika pembersihan gagal output bukan `SUCCESS` dan URI dilaporkan agar dapat ditangani.

## Troubleshooting

* Docker daemon tidak aktif: jalankan Docker Desktop dan periksa `docker version`.
* Nama container/port bentrok: periksa `docker ps -a` dan gunakan proyek/port terpisah tanpa menyentuh container lain.
* HTTP 401 saat update: periksa password dan environment Compose/test; image membuat password acak jika tidak diatur.
* Dataset tidak tampil: periksa `docker compose logs fuseki`, keberadaan file mount, dan jalankan translator ulang sebelum membuat container.
* Tes gagal: output PASS/FAIL menyebut hasil yang diharapkan/aktual; jangan menganggap kegagalan endpoint sebagai hasil inferensi.

Referensi: [Jena inference dan built-in](https://jena.apache.org/documentation/inference/), [konfigurasi Fuseki](https://jena.apache.org/documentation/fuseki2/fuseki-configuration.html), dan [Jena Assembler](https://jena.apache.org/documentation/assembler/assembler-howto.html).
