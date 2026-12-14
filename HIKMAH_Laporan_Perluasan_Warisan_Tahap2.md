# HIKMAH — Laporan Perluasan Ontologi Warisan (Tahap 2)
**Tanggal:** 1 Desember 2026  
**Input:** `HIKMAH_SROIQD_Warisan_Diperluas.owl` (versi 56 SWRL / sebelum materialisasi Drools)  
**Output:** `HIKMAH_SROIQD_Warisan_Tahap2.owl`

## Status yang dapat dipertanggungjawabkan
Ini adalah **perluasan lanjutan yang nyata**, **bukan** implementasi seluruh faraid yang siap untuk konsultasi nyata. Pengetahuan baru bersifat **kandidat klasifikasi/penentuan bagian pada premis sempit dan eksplisit**. Belum ada pembuktian eksekusi melalui Drools atau Jena, integrasi Python, OWL 2 DL profile, konsistensi ontologi dengan reasoner, atau validasi hasil oleh pakar hukum Islam.

## Perubahan terukur

| Metrik | Sebelum | Sesudah |
|---|---:|---:|
| SWRL | 56 | **75 (+19)** |
| RDF triples | 3.739 | **5.123** |
| OWL class baru | — | **18** |
| Data property baru | — | **6** |
| Individual bawaan | 12 | **12** |

**Aturan lama tidak dihapus.** Nama/label 56 SWRL lama terdeteksi semuanya pada berkas keluaran. RDF triples **bukan** jumlah aksioma OWLAPI/Protégé; hitung aksioma ulang dari Protégé bila akan dilaporkan ke dosen. Hasil setelah `Drools → OWL` juga berbeda karena proses materialisasi.

## Aturan yang ditambahkan

| Kode SWRL | Klasifikasi yang dihasilkan | Batasan eksplisit utama |
|---|---|---|
| WR32 | Satu saudara perempuan seayah — bagian 1/2 | Tanpa anak/cucu garis putra, ayah/kakek, saudara kandung atau saudara seayah laki-laki |
| WR33 | Dua atau lebih saudara perempuan seayah — **2/3 kolektif** | Sama; 2/3 untuk bersama, **bukan per individu** |
| WR34 | Saudara perempuan seayah — **1/6 pelengkap** bersama satu saudara perempuan kandung | Memerlukan `kebijakanFikihSunniKlasik = true`; perlu peninjauan kompatibilitas KHI |
| WR35 | Saudara laki-laki seayah sebagai kandidat ashabah binafsihi | Tanpa ayah/kakek/anak laki-laki/cucu laki-laki/saudara kandung |
| WR36 | Saudara perempuan kandung sebagai kandidat ashabah ma'al ghair | Bersama anak perempuan dan tanpa penghalang yang dinyatakan |
| WR37 | Saudara perempuan seayah sebagai kandidat ashabah ma'al ghair | Bersama anak perempuan, tanpa saudara kandung dan penghalang yang dinyatakan |
| WR38 (2 aturan) | Hijab saudara seayah oleh saudara perempuan kandung yang berstatus ashabah ma'al ghair | Menggunakan **kesimpulan WR36 sebagai premis** (forward chaining bertingkat) |
| WR39 | Cucu laki-laki garis putra sebagai kandidat ashabah | Tanpa anak laki-laki, generasi cucu diverifikasi |
| WR40 | Satu cucu perempuan garis putra — kandidat 1/2 | Tanpa anak, cucu laki-laki garis putra, generasi terverifikasi |
| WR41 | Dua atau lebih cucu perempuan garis putra — kandidat 2/3 **kolektif** | Kondisi serupa WR40; kesetaraan tingkat generasi harus diverifikasi |
| WR42 | Cucu perempuan garis putra — kandidat 1/6 pelengkap bersama satu anak perempuan | Tanpa anak laki-laki atau cucu laki-laki garis putra, generasi terverifikasi |
| WR43 | Cucu perempuan garis putra terhalang dua atau lebih anak perempuan | Hanya jika tidak ada cucu laki-laki garis putra yang mengubah ketentuan |
| WR44 (2 aturan) | Nenek dari pihak ibu/ayah sebagai **kandidat** 1/6 | Ibu tidak ada; hanya satu nenek layak, kelayakan diverifikasi |
| WR45 | Kakek dari ayah sebagai **kandidat** 1/6 | Ayah tidak ada, ada anak laki-laki, kedudukan kakek diverifikasi |
| WR46 | Penanda kasus harta bersama | `adaHartaBersama = true`; **tidak** menetapkan bagian faraid |
| WR47 | Penanda wasiat yang sudah diverifikasi | `adaWasiatTerverifikasi = true`; **tidak** menetapkan hasil wasiat |
| WR48 | Penanda kasus ahli waris pengganti menurut KHI | Individu kandidat hidup dan hubungan terverifikasi; **tidak** menghitung bagian pengganti |

Jumlah 19 SWRL baru. Semua rules menggunakan klasifikasi pihak (individual kerabat) yang dihubungkan dengan kasus lewat `memilikiKerabatKandidat`, kecuali tiga penanda WR46–48 yang mengklasifikasikan kasus.

### Class baru (18)
- `BagianSaudaraSeayahPerempuanSetengah`
- `BagianSaudaraSeayahPerempuanDuaPertigaKolektif`
- `BagianSaudaraSeayahPerempuanSeperenamPelengkap`
- `SaudaraSeayahLakiLakiAshabahBinafsihi`
- `SaudaraKandungPerempuanAshabahMaalGhair`
- `SaudaraSeayahPerempuanAshabahMaalGhair`
- `CucuLakiLakiGarisPutraAshabah`
- `BagianCucuPerempuanGarisPutraSetengah`
- `BagianCucuPerempuanGarisPutraDuaPertigaKolektif`
- `BagianCucuPerempuanGarisPutraSeperenamPelengkap`
- `BagianNenekSeperenamKandidat`
- `BagianKakekSeperenamKandidat`
- `TerhalangOlehDuaAnakPerempuan`
- `TerhalangOlehSaudaraKandungPerempuanAshabah`
- `CalonAhliWarisMemerlukanKajian`
- `KasusWarisAdaKondisiHartaBersama`
- `KasusWarisAdaWasiat`
- `KasusWarisMembutuhkanKebijakanPengganti`

### Data property baru (6)
- `jumlahNenekPenerimaLayak` — `xsd:integer`
- `kondisiNenekSudahDiverifikasi` — `xsd:boolean`
- `kondisiKakekSudahDiverifikasi` — `xsd:boolean`
- `kondisiGenerasiCucuTerverifikasi` — `xsd:boolean`
- `tidakAdaAshabahLebihDekatTerverifikasi` — `xsd:boolean` (disediakan untuk perluasan lanjutan)
- `kebijakanFikihSunniKlasik` — `xsd:boolean`

Property yang belum digunakan rule sengaja tetap tidak dipakai untuk menarik kesimpulan. Nilai kosong **bukan** otomatis `false` atau nol (Open World Assumption).

## Contoh cara menguji nanti di Protégé (pada SALINAN saja)

**A. Saudara perempuan seayah tunggal:** buat `KasusWarisan` dan individual kerabat `SaudaraSeayahPerempuan`, hubungkan `memilikiKerabatKandidat`, set `hidupSaatPewarisWafat = true`, `hubunganKeluargaTerverifikasi = true`, `faktaSilsilahLengkap = true`. Lengkapi semua atribut case yang dipersyaratkan WR32 dengan nilai eksplisit (ayah/kakek false; jumlah anak/cucu, saudara kandung, saudara seayah laki-laki nol; `jumlahSaudaraSeayahPerempuan = 1`). Inferred type yang ditargetkan: `BagianSaudaraSeayahPerempuanSetengah`. **Ini belum hasil test eksekusi**.

**B. Ashabah ma'al ghair:** buat satu saudara perempuan kandung hidup terverifikasi, satu anak perempuan dan nol anak laki-laki, nol cucu laki-laki garis putra, ayah/kakek false, saudara kandung laki-laki nol, fakta keluarga lengkap. Target: `SaudaraKandungPerempuanAshabahMaalGhair`. Jika juga ada kerabat seayah terverifikasi, WR38 dapat memakai hasil tersebut sebagai penghalang. **Ini belum hasil test eksekusi**.

**C. Kontrol negatif:** hapus `faktaSilsilahLengkap`, atau ubah status hubungan kerabat menjadi tidak terverifikasi. Aturan WR32–45 semestinya tidak menembak hanya karena jumlah keluarga. Verifikasi negatif ini wajib melalui engine nyata.

## Pengujian yang SUDAH dikerjakan
- RDF/XML hasil diserialisasi dan diparse kembali dengan `rdflib`.
- 56 label SWRL awal dipertahankan; total 75 label SWRL unik.
- Setiap aturan memiliki list body/head yang dapat dibaca, predicate/argument, dan variabel head muncul pada body.
- Beberapa syarat penjaga seperti `kebijakanFikihSunniKlasik` dan `kondisiGenerasiCucuTerverifikasi` diuji secara struktural.
- Jumlah 12 NamedIndividual bawaan tidak berubah.

File `test_faraid_tahap2.py` dapat menjalankan ulang **smoke-test struktur saja**, bukan uji reasoning.

## Belum lengkap / tetap wajib diputuskan sebelum mengklaim sistem pakar lengkap
1. Semua variasi bagian cucu dan kakek saat berhadapan dengan saudara, cucu lintas generasi, dan kerabat ashabah yang lebih dekat.
2. Status kakek bersama saudara: perbedaan mazhab dan kebijakan KHI; nenek berlapis dan pembagian kolektif nenek.
3. Semua konfigurasi ashabah (`binafsihi`, `bil ghair`, `ma'al ghair`), urutan prioritas paman/keponakan/sepupu, dan `dzawil arham`.
4. Pembagian ahli waris pengganti menurut KHI 185, bukan sekadar penanda.
5. Kelengkapan pelaksana `aul/radd` semua penerima, kebijakan KHI 192–193 dan perubahan mazhab.
6. Hak waris/halangan status agama, pembunuhan, ketidakpastian kematian, anak dalam kandungan, status nasab dan konflik hukum.
7. Penghitungan nilai harta bersama, kewajiban, wasiat, hibah, pengurangan hutang, dan persetujuan pembagian.
8. Penalaran individu dan total tiap kelompok, agar bagian **kolektif** tidak salah dikalikan per orang.
9. Pengembangan `engine/warisan.py`, `jena/reasoning.rules`, translasi SWRL, frontend, kasus uji, dan review pakar.
10. Perbaikan kemungkinan kesalahan hierarki `KasusKonsultasi` dalam salinan Protégé sebagaimana pernah terlihat. Jangan menyimpan materialisasi Drools ke file utama pengembangan.

**Penting:** Label klasifikasi seperti `BagianSaudaraSeayahPerempuanDuaPertigaKolektif` **tidak menyatakan tiap individu mendapat 2/3**. Pembagian nominal, alokasi sisa, dan konflik/penghalang harus diputuskan secara global oleh engine yang teruji. Beberapa aturan baru mengikuti *faraid Sunni klasik* dan secara sengaja diberi flag pilihan agar tidak diam-diam dianggap sebagai hukum KHI Indonesia.

## Referensi yang dipakai untuk rancangan
- KHI Buku II, terutama Pasal 171–185 dan 192–193. Portal konsultasi BPHN: https://literasihukum.bphn.go.id/konsultasi-hukum/24272
- KHI Pasal 185 (ahli waris pengganti), BPHN: https://literasihukum.bphn.go.id/konsultasi-hukum/3127
- Ketentuan faraid klasik dari sumber fikih perlu ditentukan mazhab dan divalidasi ahli sebelum diaktifkan pada kasus riil.

## Tahap integrasi selanjutnya
1. **Buka file keluaran baru** di Protégé dan verifikasi semua class/rule dari WR32–WR48.
2. **Validasi OWL 2 DL Profile** dan konsistensi dengan Pellet/OWLAPI; nilai DL Expressivity SROIQ(D) saja tidak cukup.
3. Terjemahkan dan uji 75/75 SWRL di `scripts/swrl_to_jena.py`; jalankan `jena/reasoning.rules` hasil baru di Fuseki, cek test positif dan negatif.
4. Integrasikan fakta *individual* kerabat dengan `engine/warisan.py` serta frontend. **Jangan buka cakupan nominal baru sebelum validasi pakar dan regression pass.**
