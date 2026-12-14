# Laporan pengujian HIKMAH

## Aplikasi lengkap — hasil terbaru

Statistik pada bagian terdahulu adalah **historis**, bukan kondisi ontologi terbaru. Baseline terbaru tetap 1.696 triple, 375 aksioma OWL dan 31 SWRL rule, 31 Jena rule serta satu inheritance; tidak dilakukan penghitungan ulang ROBOT pada tahap ini. Hash OWL sebelum dan sesudah `63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7`.

| Suite | PASS / FAIL | Durasi proses | Exit |
|---|---:|---:|---:|
| `test_csp.py` | 4 / 0 | 12,75 s | 0 |
| `test_api.py` | 7 / 0 | 8,55 s | 0 |
| `test_warisan.py` | 41 / 0 | 5,99 s | 0 |
| `test_zakat.py` | 30 / 0 | 6,80 s | 0 |
| `test_reasoning.py` | 31 / 0 | 3,21 s | 0 |
| Total | 113 / 0 | suite dijalankan paralel; API diulang setelah penyesuaian serialisasi | semua 0 |

Pengujian CSP mencakup solusi, penghalang, keunikan penempatan, uang integer, konsistensi residual, infeasible dan UNKNOWN tersimulasi; API mencakup health, warisan, aul/radd, zakat, nominal null, CSP dengan hak dihitung ulang, input tidak valid/hilang/di luar cakupan dan Fuseki tidak tersedia. Peringatan deprecation Starlette TestClient/httpx teramati, tanpa kegagalan tes. `node --check frontend/script.js` exit 0.

Smoke test HTTP dengan Uvicorn lokal: `/`, tiga halaman konsultasi, `/static/script.js`, `/docs`, dan `/api/health` masing-masing HTTP 200; POST warisan `SUCCESS` bersih 600.000.000, zakat mal `SUCCESS` 4.250.000, zakat perdagangan `SUCCESS` 6.500.000. POST CSP `OPTIMAL`: anak laki-laki 1 rumah Rp300 juta; anak laki-laki 2 mobil Rp150 juta dan uang Rp150 juta. Ini satu solusi, bukan satu-satunya.

Chrome headless melalui Playwright, dengan Fuseki dan Uvicorn nyata: pada ketiga halaman klik contoh sintetis lalu submit, masing-masing menampilkan Rp600.000.000, Rp4.250.000 dan Rp6.500.000; pada warisan konfirmasi residual dan klik CSP menghasilkan `OPTIMAL` dengan alokasi tersebut. Playwright dipasang untuk pengujian lingkungan, bukan dependensi runtime aplikasi. Tidak dilakukan audit aksesibilitas, browser lintas perangkat atau keamanan produksi.

## Pengujian modul zakat — tambahan, tanpa mengganti laporan terdahulu

Pengujian akhir terhadap Fuseki nyata dilakukan setelah perubahan modul zakat. Durasi berikut waktu keseluruhan proses yang diukur stopwatch, bukan jumlah durasi setiap kasus.

| Perintah | Hasil aktual | Durasi | Exit code |
|---|---:|---:|---:|
| `python -m unittest discover -s tests -p test_zakat.py -q` | 30 PASS, 0 FAIL | 7,05 s | 0 |
| `python -m unittest discover -s tests -p test_warisan.py -q` | 41 PASS, 0 FAIL | 6,17 s | 0 |
| `python -u tests/test_reasoning.py` | 31 PASS, 0 FAIL | 3,12 s | 0 |

Total 102 tes, termasuk 72 regresi. Sebelum perubahan baseline 41/41 dan 31/31 juga lulus. Tes dijalankan paralel; waktu masing-masing dapat dipengaruhi beban. SHA-256 `quran_kbr_keuangan_islam_swrl.owl` sebelum dan sesudah: `63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7`. OWL tidak diubah; ukuran baseline 375 aksioma tetap di bawah batas 500, bukan penghitungan ulang aksioma pada pengujian ini.

| Kasus | Expected dan actual pada tes | Hasil |
|---|---|---|
| ZM01 | nisab 127.500.000; nominal 4.250.000; AS01 dan ZK01 | PASS |
| ZM02 | emas 2,5 gram, ekuivalen 3.750.000; AS02 | PASS |
| ZM03 | tepat nisab diterima, ZK01 muncul | PASS |
| ZM04 | nisab false; tanpa ZK01 dan nominal null | PASS |
| ZM05 | rumah dan mobil AS06, tidak masuk basis | PASS |
| ZM06 | riwayat tidak ada → INCOMPLETE_DATA | PASS |
| ZM07 | kepemilikan tidak diketahui → INCOMPLETE_DATA | PASS |
| ZM08 | kandidat uang dan emas → OUT_OF_SCOPE | PASS |
| ZP01 | aset 300 juta, pengurang 40 juta, basis 260 juta, nominal 6,5 juta; AS03–05, AS07, ZK01 | PASS |
| ZP02 | dua aset operasional AS07, basis tetap 260 juta | PASS |
| ZP03 | kendaraan untuk dijual AS03, basis 290 juta | PASS |
| ZP04 | utang jangka panjang tanpa jatuh tempo dalam periode: pengurang 0 | PASS |
| ZP05 | angsuran jangka panjang dalam periode diperhitungkan: pengurang 50 juta, nominal 6,25 juta | PASS |
| ZP06 | utang melebihi aset: basis 0, tanpa ZK01, nominal null | PASS |
| ZP07 | basis di bawah nisab, tanpa ZK01 | PASS |
| ZP08 | piutang bermasalah → OUT_OF_SCOPE | PASS |

Tes tambahan mencakup tanggal dan nominal tidak valid, harga nonpositif, duplikasi, angka desimal dan pembulatan, batas tahun Hijriah, celah riwayat dan penurunan nisab, angsuran, dalil, isolasi kasus paralel, perubahan fakta/relasi antar tahap, cleanup setelah sukses dan error, serta koneksi gagal tanpa fallback hukum. Ini bukan bukti transaksi atomik atau audit independen riwayat.

**Usulan SWRL, belum diterapkan:** setelah persetujuan pakar dan pemilihan kosakata/aksioma, rumuskan kelas kesimpulan terbatas untuk syarat nisab atau haul yang secara eksplisit dievaluasi false (bukan inferensi dari ketiadaan); aturan klasifikasi utang yang relevan memerlukan fakta saldo, periode dan jadwal yang memadai; nisab dan haul tetap memerlukan komputasi numerik/temporal dan provenance di luar subset SWRL saat ini. Jangan menyatakan `tidak wajib` hanya berdasarkan tidak adanya ZK01. Usulan tersebut perlu audit konflik, open-world, sumber fikih, kapasitas 500 aksioma, dan persetujuan sebelum mengubah OWL. Kebijakan riwayat harian, kalender, gabungan uang–emas, tunggakan dan periode angsuran memerlukan validasi pakar; sumber dan batasnya dijelaskan di README.

## Lingkungan dan knowledge base

- Apache Jena Fuseki: **5.1.0**; image komunitas `stain/jena-fuseki:5.1.0`.
- Compose project `hikmah-ekonomi`, container `hikmah-ekonomi-fuseki-1`, status saat pengujian: **running**.
- Dataset `http://localhost:3032/hikmah`; query `/hikmah/query`, update `/hikmah/update`. Akses host dibatasi ke localhost.
- OWL: **859 RDF triple** dan **18 SWRL rule**; translator menghasilkan **18 Jena Rules** dan `jena/hierarchy.rules` menambahkan **1 aturan pendukung**. Fuseki memuat konfigurasi dan aturan tersebut serta menjalankan inferensi yang diuji di bawah.
- SHA-256 OWL sebelum dan setelah pekerjaan: `EC06D598B1504A67E4A5841EDC5B5997F311940D4095F1F59943148B0C9B6746`.
- Port 3030 digunakan container `apache-jena-fuseki` dan port 3031 digunakan `hikmah-verify` dari pekerjaan sebelumnya; keduanya tidak diubah. Container `hikmah-fuseki` adalah milik proyek lain dan tidak diubah.

## Hasil integrasi otomatis

Pengukuran ulang dengan `FUSEKI_URL=http://127.0.0.1:3032/hikmah python tests/test_reasoning.py` pada Fuseki sungguhan: **31 test, 31 PASS, 0 FAIL**, durasi total **3,38 detik**, dan **exit code 0**. Tabel ini mencatat expected dan hasil aktual dari ASK SPARQL; `true` berarti kelas teramati, `false` berarti tidak teramati. Pembersihan setiap URI kasus juga diperiksa dengan ASK dan menghasilkan expected `false`, actual `false`.

Diagnostik performa: satu request query menggunakan `localhost` terukur sekitar **2,09 detik**, sedangkan `127.0.0.1` sekitar **0,047 detik**; keduanya HTTP 200. Tidak ditemukan timeout atau infinite loop pada pengukuran ini. Runner menggunakan IPv4 eksplisit secara default, menampilkan durasi tiap kasus, dan menerapkan timeout 30 detik per request. Pengukuran berbeda dapat terjadi di lingkungan lain.

Pengulangan terpisah yang sudah berjalan menggunakan `localhost` juga selesai: **31/31 PASS, 0 FAIL, 296,69 detik, exit code 0**. Perbedaan durasi diamati pada lingkungan ini; kedua pengulangan menggunakan Fuseki Compose yang sama.

### Coverage 18 aturan SWRL

| Aturan | Test positif |
| --- | --- |
| WR01–WR06 | T01–T06, masing-masing berurutan |
| WR07 | T07, juga T08 |
| WR08 | T08, menggunakan hasil WR07 |
| WR09–WR10 | T09–T10, masing-masing berurutan |
| AS01–AS07 | T11–T17, masing-masing berurutan |
| ZK01 | T18 pribadi dan T19 perdagangan; T20–T22 negatif/missing facts |

Seluruh 18 aturan mempunyai minimal satu pengujian positif. Pengujian negatif, missing facts, inheritance, perubahan/penghapusan, dan isolasi tercantum pada tabel berikut; ini tidak berarti setiap kombinasi input yang mungkin sudah teruji.

| Test | Expected dan actual | Hasil |
| --- | --- | --- |
| T01 / WR01 | `BagianIstriSeperdelapan`: true / true | PASS |
| T02 / WR02 | `BagianIstriSeperempat`: true / true | PASS |
| T03 / WR03 | `BagianSuamiSeperempat`: true / true | PASS |
| T04 / WR04 | `BagianSuamiSetengah`: true / true | PASS |
| T05 / WR05 | `BagianIbuSeperenam`: true / true | PASS |
| T06 / WR06 | `BagianDasarAyahSeperenam`: true / true | PASS |
| T07 / WR07 | `AnakLakiLakiAshabah`: true / true | PASS |
| T08 / WR07→WR08 | `AnakLakiLakiAshabah`, `SaudaraKandungTerhalangOlehAnakLakiLaki`: true / true untuk masing-masing | PASS |
| T09 / WR09 | `BagianAnakPerempuanTunggal`: true / true | PASS |
| T10 / WR10, tepat dua | `BagianAnakPerempuanDuaPertiga`: true / true | PASS |
| T11 / AS01 | `AsetSimpananZakat`: true / true | PASS |
| T12 / AS02 | `EmasSimpananZakat`: true / true | PASS |
| T13 / AS03 | `StokDagang`: true / true | PASS |
| T14 / AS04 | `KasDagang`: true / true | PASS |
| T15 / AS05 | `PiutangDagangLancar`: true / true | PASS |
| T16 / AS06 | `BarangPribadiNonZakat`: true / true | PASS |
| T17 / AS07 | `BarangOperasionalNonZakat`: true / true | PASS |
| T18 / ZK01 pribadi | `KasusZakat`, `ZakatWajibDalamCakupan`: true / true untuk masing-masing | PASS |
| T19 / ZK01 perdagangan | `KasusZakat`, `ZakatWajibDalamCakupan`: true / true untuk masing-masing | PASS |
| T20 / nisab false | `ZakatWajibDalamCakupan`: false / false | PASS |
| T21 / haul false | `ZakatWajibDalamCakupan`: false / false | PASS |
| T22 / kepemilikan belum diketahui | `ZakatWajibDalamCakupan`: false / false | PASS |
| Jumlah anak belum diketahui | WR01 dan WR02: false / false untuk masing-masing | PASS |
| Jumlah istri nol | WR01 dan WR02: false / false untuk masing-masing | PASS |
| Waris di luar cakupan | WR07: false / false | PASS |
| Tujuan aset belum diketahui | AS03, AS06, AS07: false / false untuk masing-masing | PASS |
| Boolean ibu hidup false | WR05: false / false | PASS |
| Beberapa aturan | WR01, WR05, WR06, WR07: true / true untuk masing-masing | PASS |
| Perubahan dan penghapusan | AS06 awal true / true; setelah perubahan AS06 false / false dan AS03 true / true; setelah penghapusan AS03 false / false | PASS |
| Metadata | WR07 true / true; ASK kode WR07 dan ayat beserta teks Arab dan terjemahan expected true / actual true | PASS |
| URI kasus terpisah | WR07 true / true; WR08 false / false | PASS |

## Bukti SPARQL aktual

Kasus sementara menerima hanya tipe `KasusWarisDalamCakupan`, jumlah anak laki-laki 1, dan jumlah saudara kandung 1. Query (URI di bawah adalah URI uji unik yang telah dibersihkan):

```sparql
PREFIX k: <http://kbr.quran.expert/ontology#>
SELECT ?kode ?ayat WHERE {
  <urn:hikmah:proof:37979022701246aab5e41f03071712b6:waris> a ?c .
  ?c k:kodeAturan ?kode; k:didukungOleh/k:kodeAyat ?ayat .
} ORDER BY ?kode ?ayat
```

| Kode aktual | Ayat aktual |
| --- | --- |
| WR07 | 4:11 |
| WR08 | 4:11 |
| WR08 | 4:176 |

WR08 memakai kelas hasil WR07 sebagai premis; kelas tersebut tidak diberikan sebagai input. Ini membuktikan forward chaining bertingkat untuk data uji ini.

Pada kasus lain, hanya tipe `KasusZakatPribadi` diberikan, ditambah tiga status `true`. ASK terhadap `KasusZakat` mengembalikan `true` dan ASK terhadap `ZakatWajibDalamCakupan` juga `true`, membuktikan pewarisan kelas yang dibutuhkan ZK01.

Pengujian perubahan dan penghapusan fakta aset menghasilkan:

| Keadaan | ASK `BarangPribadiNonZakat` | ASK `StokDagang` |
| --- | --- | --- |
| Tujuan `pribadi` | `true` | — |
| Diganti menjadi `dijual_kembali` | `false` | `true` |
| Fakta `dijual_kembali` dihapus | — | `false` |

Query `zakat_mal.rq` dan `zakat_perdagangan.rq` juga diuji dengan dua kasus berbeda: masing-masing mengembalikan empat baris, subjek hanya kasus dan aset terpilih, serta kode AS01 dan ZK01; tidak mengembalikan aset kasus lain. Fakta uji dibersihkan setelah pemeriksaan.

## Keterbatasan

Tidak diketahui bukan berarti nol atau `false`; ketiadaan hasil bukan kesimpulan hukum negatif. Pada tahap pengujian sebelumnya, kelas cakupan waris diberikan sebagai fakta uji; modul warisan berikutnya menambahkan validasi cakupan yang terbatas. Rule reasoner ini bukan implementasi seluruh OWL DL atau SWRL. Basis ontologi dan fakta berbagi graph in-memory yang dapat diubah oleh admin; tidak ada isolasi keamanan produksi atau persistensi kasus. Aturan dan hasil masih memerlukan validasi pakar fikih.

## Pengujian modul warisan dan numeric reasoning

Pengukuran setelah implementasi pada Fuseki `http://127.0.0.1:3032/hikmah`:

| Suite | Test | PASS | FAIL | Durasi proses | Exit code |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unit warisan | 14 | 14 | 0 | termasuk dalam suite gabungan | 0 |
| Integrasi warisan Jena nyata | 8 | 8 | 0 | termasuk dalam suite gabungan | 0 |
| Gabungan `python -m unittest discover -s tests -p test_warisan.py -v` | 22 | 22 | 0 | 3,32 detik | 0 |
| Regression `python tests/test_reasoning.py` | 31 | 31 | 0 | 2,47 detik | 0 |
| Total unik gabungan dan regression | 53 | 53 | 0 | suite berjalan paralel | 0 / 0 |

`unittest` mengelompokkan beberapa variasi input sebagai subtest dalam satu test; jumlah di atas adalah jumlah test method, bukan jumlah semua kombinasi individual. OWL SHA-256 sebelum dan sesudah: `EC06D598B1504A67E4A5841EDC5B5997F311940D4095F1F59943148B0C9B6746`.

### Expected dan actual test warisan

| Test | Expected / actual | Hasil |
| --- | --- | --- |
| W01 | Istri 35 juta; dua anak laki-laki masing-masing 98 juta; anak perempuan 49 juta; WR01, WR07, WR08 dan saudara terhalang / sama | PASS |
| W02 | Suami 30 juta, ayah 20 juta, ibu 20 juta, anak laki-laki 50 juta / sama | PASS |
| W03 | Dua istri masing-masing 15 juta, anak laki-laki 210 juta / sama | PASS |
| W04 | Anak laki-laki tunggal mendapat harta bersih 280 juta / sama | PASS |
| W05 | Anak laki-laki 60 juta, anak perempuan 30 juta / sama | PASS |
| Isolasi dua URI | WR08 dan WR01 muncul pada kasus pertama, tidak pada kasus kedua / sama | PASS |
| Pembersihan sukses dan kegagalan setelah insert | ASK untuk URI kasus false pada kedua kondisi / sama | PASS |
| Karakter khusus dalam nama aset | Tidak mengubah SPARQL; total 280 juta / sama | PASS |
| `test_fraction_and_fixed` | 1/8 + 1/6 = 7/24 / 7/24 | PASS |
| `test_aul_math` | 3/15, 2/15, 2/15, 8/15 / sama; hanya operasi matematika | PASS |
| `test_rounding` | Pembagian 10 rupiah untuk tiga orang: 4, 3, 3 / sama | PASS |
| `test_net_multiple` | Harta bersih 280.000.001 / sama | PASS |
| `test_invalid_numbers` | Nominal negatif/float/NaN, utang negatif, jumlah negatif/float/boolean → `INVALID_INPUT` / sama | PASS |
| `test_missing_not_zero` | Null/hilang → `INCOMPLETE_DATA` / sama | PASS |
| `test_ownership_confirmation` | Konfirmasi hilang/false → `INCOMPLETE_DATA` / sama | PASS |
| `test_duplicates_and_spouse` | Duplikat dan pasangan tidak konsisten → `INVALID_INPUT` / sama | PASS |
| `test_exhausted_and_insolvent` | `NO_DISTRIBUTABLE_ESTATE`; kewajiban tak terbayar 0 atau 1 / sama | PASS |
| `test_out_of_scope` | Ahli waris lain, radd, ayah ashabah, saudara, tidak ada ahli waris, kondisi khusus → `OUT_OF_SCOPE` / sama | PASS |
| `test_missing_and_conflicting_inference` | `INSUFFICIENT_KNOWLEDGE` / `INFERENCE_CONFLICT` / sama | PASS |
| `test_no_fallback_when_inference_missing` | `INSUFFICIENT_KNOWLEDGE`, fakta dibersihkan dan tidak ada pembagian / sama | PASS |
| `test_no_fallback_when_unreachable` | `CONNECTION_ERROR`, tanpa pembagian / sama | PASS |
| `test_rdf_validation_aggregation_and_scope` | Anak 2+1 → `jumlahAnak` 3, kelas cakupan ada hanya untuk kasus diterima / sama | PASS |

Untuk W01, metadata SELECT aktual dari Jena: WR01 → ayat 4:12; WR07 → 4:11; WR08 → 4:11 dan 4:176. Output juga berisi teks Arab dan terjemahan dari ontologi. Total distribusi 280 juta, sisa 0; pecahan kolektif berturut-turut 1/8, 7/10 dan 7/40. Trace adalah penjelasan aplikasi, bukan log firing internal Jena.

Kendala yang belum diselesaikan: kasus tanpa anak laki-laki ditolak karena residu, radd dan ayah sebagai ashabah belum lengkap; aul hanya diuji matematika, tidak dinyatakan berlaku untuk kasus hukum. Konfirmasi kepemilikan dan ketiadaan kondisi khusus berasal dari input dan belum dapat diaudit otomatis. Inference model dan fakta berbagi base graph, belum ada persistensi/isolasi produksi, dan perubahan OWL masih menunggu persetujuan serta validasi pakar. Jumlah aksioma OWL belum dihitung; 859 triple bukan jumlah aksioma.

## Implementasi perluasan faraid — pengujian terbaru

Bagian sebelumnya adalah hasil tahap terdahulu; pembatasan dan jumlahnya tidak menggantikan status terbaru di bawah. OWL baru dimuat ke Fuseki `http://127.0.0.1:3032/hikmah`; sebelum restart, dataset lama diperiksa setara dengan OWL lama setelah normalisasi literal RDF 1.1 sehingga tidak ada fakta kasus tambahan yang teramati.

| Statistik | Sebelum | Sesudah |
| --- | ---: | ---: |
| RDF triple | 859 | 1.696 |
| Named class | 35 | 45 |
| Object property | 6 | 6 |
| Data property | 31 | 36 |
| Annotation property | 3 | 3 |
| SWRL rule / Jena rule hasil translator | 18 / 18 | 31 / 31 |
| Aturan pendukung subclass | 1 | 1 |
| Aksioma menurut ROBOT 1.9.8/OWLAPI, termasuk Rule | 302 | 375 |

**WR11C ditunda**, sehingga tidak ada klaim 32 aturan. WR11B dan WR16A/B yang aktif mensyaratkan jumlah saudara relevan **nol**; pengaruh saudara tanpa anak laki-laki tetap ditolak. RDF/XML berhasil diparse RDFLib; translator berhasil memproses 31/31 aturan tanpa melewati kegagalan. Ke-18 aturan lama menghasilkan teks translasi yang identik dan seluruh triple lama tanpa blank node tetap ditemukan; blank node pada RDF/XML dapat berganti identitas ketika diserialisasi. Pengujian Fuseki membuktikan eksekusi project ini, bukan dukungan penuh SWRL/OWL DL. Profil ROBOT tetap `owl2_dl=false` dengan tiga `UseOfUndeclaredDatatype` untuk `xsd:date`; `xsd:dateTime` tidak dipaksakan karena berbeda semantik tanggal-hari versus tanggal-waktu. `logical_axiom_count` ROBOT adalah 131, metrik terpisah dari 375 aksioma total.

Hash SHA-256 OWL lama dan backup `quran_kbr_keuangan_islam_swrl.backup.owl`: `EC06D598B1504A67E4A5841EDC5B5997F311940D4095F1F59943148B0C9B6746`. Hash OWL baru: `63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7`.

| Suite aktual | Total | PASS | FAIL | Durasi proses | Exit code |
| --- | ---: | ---: | ---: | ---: | ---: |
| `test_warisan.py` | 41 | 41 | 0 | 5,65 detik | 0 |
| `test_reasoning.py` regression | 31 | 31 | 0 | 2,28 detik | 0 |
| **Total unik** | **72** | **72** | **0** | suite berjalan paralel | **0 / 0** |

Ke-53 test baseline tercakup: 22 test warisan lama dan 31 regression Jena, dengan fixture lama ditambah nol eksplisit untuk dua field saudara. Total 41 test warisan saat ini terdiri dari 15 unit, 8 integrasi waris lama, dan 18 test mode lanjutan. Opsi `extended=True` dipilih secara eksplisit agar kontrak test lama `OUT_OF_SCOPE` tidak diubah; mode default tetap legacy.

### F01–F08: expected dan actual

Semua nominal dalam rupiah; expected dan actual sama dan masing-masing test **PASS**.

| Test | Expected / actual | Metode aktual |
| --- | --- | --- |
| F01 | Ibu 40.000.000; ayah 80.000.000 | `furudh_ashabah` |
| F02 | Suami 60.000.000; ibu 20.000.000; ayah 40.000.000 | `furudh_ashabah` |
| F03 | Istri 30.000.000; ibu 30.000.000; ayah 60.000.000 | `furudh_ashabah` |
| F04 | Anak perempuan 60.000.000; ayah 60.000.000 | `furudh_ashabah` |
| F05 | Istri 15.000.000; anak perempuan 105.000.000 | `radd` |
| F06 | Dua anak perempuan masing-masing 60.000.000 | `radd` |
| F07 | Suami 30.000.000; ayah 20.000.000; ibu 20.000.000; dua anak perempuan masing-masing 40.000.000 | `aul` |
| F08 | Ibu 30.000.000; anak perempuan 90.000.000 | `radd` |

F05 tahap pertama mengembalikan kelas `BagianIstriSeperdelapan`, `BagianAnakPerempuanTunggal` dan `TidakAdaAshabahTercakup`; setelah fakta jumlah tetap 5/8, tahap kedua mengembalikan `RaddLayak` dan `PenerimaRaddAnakPerempuan`. F07 menggunakan total awal 15/12 dan kelas `AulLayak`. Hasil diambil melalui SPARQL, bukan kelas yang diassert manual. Quran metadata dicatat di output; kode kelompok kelas tidak membuktikan urutan firing Jena.

### Cakupan aturan tambahan

| Aturan aktif | Positif yang diuji pada Jena | Hasil |
| --- | --- | --- |
| WR11A | `test_wr11a_and_wr13_rule_positives`: kelas ibu sepertiga pada fakta sintetis; aplikasi tetap menolak ibu saja | PASS |
| WR11B | F01 | PASS |
| WR12 | F01 dan F04 | PASS |
| WR13 | `test_wr11a_and_wr13_rule_positives`, `test_advanced_hijab_and_rounding` | PASS |
| WR14 | F07 | PASS |
| WR15A / WR15D | F05: radd satu anak perempuan / penerimanya | PASS |
| WR15B / WR15E | F06: radd dua anak perempuan / penerimanya | PASS |
| WR15C | F08: ibu sebagai penerima radd | PASS |
| WR16A / WR16B | F02 / F03 | PASS |
| WR17 | F05/F06: ketiadaan ashabah subset tertutup | PASS |

Kode anotasi kelas WR11, WR15, WR16 adalah kode **kelompok** untuk kelas dengan alternatif premis, bukan log derivation individual. Kasus uji di atas menggunakan premis alternatif yang saling eksklusif; firing individual belum direkam melalui derivation logging.

Tambahan pengujian PASS mencakup total tepat satu tidak mengaktifkan aul/radd, ayah sebagai ashabah mencegah radd, nilai nol pembilang tidak mengaktifkan radd, missing saudara, saudara yang belum tervalidasi, ibu saja, inferensi bertentangan, penerima radd ibu yang hilang, perubahan fakta atau penghapusan kelas cakupan antar tahap, pembersihan setelah error, isolasi kasus dua tahap dan pembulatan satu rupiah. Uji missing recipient memakai pembungkus respons untuk mensimulasikan hilangnya kelas, bukan mengassert kesimpulan palsu ke Fuseki.

**Keterbatasan:** kebijakan radd mengikuti pilihan Sunni klasik yang mengecualikan pasangan, bukan klaim satu-satunya hukum di Indonesia; interpretasi KHI Pasal 193 dapat berbeda. Saudara yang relevan ketika anak laki-laki tidak ada, saudara seayah/seibu nonnol, ibu sebagai satu-satunya ahli waris, ahli waris di luar keluarga inti, dan kondisi khusus tetap ditolak. Pemeriksaan snapshot tidak merupakan transaksi atomik atau mekanisme keamanan antar-klien. Validasi pakar faraid belum dilakukan.
