# AUDIT SROIQ(D) HIKMAH

Dibuat: 2026-11-21T12:50:11.474908+00:00

## 1. Identitas file

- File diminta: `C:\Users\HP Victus\Documents\KNOWLEDGE BASE REASONING\PROJECT\EKONOMI-ISLAM\quran_kbr_keuangan_islam_swrl.owl`
- File diaudit: `C:\Users\HP Victus\Documents\KNOWLEDGE BASE REASONING\PROJECT\EKONOMI-ISLAM\quran_kbr_keuangan_islam_swrl.owl`
- Fallback: **TIDAK**
- SHA-256: `63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7`
- SHA-256 baseline: `63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7`; cocok: **YA**.
- Ukuran: 190891 bytes; 2933 baris
- Perlindungan: audit read-only; file OWL tidak ditulis.

## 2. Statistik ontology

- RDF triples (RDFLib): **1696**
- Named classes: **45**
- Object properties: **6**
- Data properties: **36**
- Named individuals: **9**
- SWRL rule individuals: **31**
- Named individuals eksplisit (`owl:NamedIndividual`): **9**

### Verifikasi versi ontology

- File utama yang diaudit memiliki **31** aturan SWRL.
- Backup: `C:\Users\HP Victus\Documents\KNOWLEDGE BASE REASONING\PROJECT\EKONOMI-ISLAM\quran_kbr_keuangan_islam_swrl.backup.owl` memiliki **18** aturan SWRL, 859 RDF triples, SHA-256 `EC06D598B1504A67E4A5841EDC5B5997F311940D4095F1F59943148B0C9B6746`.
- File utama berbeda dari backup: **YA**.

- Object property names: kbr:alokasiAset, kbr:alokasiKepada, kbr:memilikiAset, kbr:memilikiCalonAhliWaris, kbr:memilikiPewaris, kbr:memilikiUtang

## 2a. Kesesuaian dengan project aktif

- Project root: `C:\Users\HP Victus\Documents\KNOWLEDGE BASE REASONING\PROJECT\EKONOMI-ISLAM`
- Docker/translator/config menunjuk ontology utama: **YA**
- `test_warisan.py` tersedia dan memakai JenaService: **YA**
- `test_zakat.py` tersedia dan memakai JenaService: **YA**

- OWLAPI axioms: **375**
- OWLAPI logical axioms: **162**

## 3. Tabel audit enam unsur SROIQ(D)

| Unsur | Status | Aksioma aktual | Contoh inferensi | Keterangan |
|---|---|---|---|---|
| S | **BELUM ADA** | Tidak ditemukan `owl:TransitiveProperty`. | Tidak ada inferensi transitif aktual. | Role transitivity belum didemonstrasikan. |
| R | **BELUM ADA** | Tidak ditemukan `rdfs:subPropertyOf` atau `owl:propertyChainAxiom`. | Tidak ada inferensi hierarki/rantai aktual. | Hierarki sederhana dan complex role inclusion sama-sama belum ada. |
| O | **BELUM ADA** | Tidak ditemukan `owl:oneOf`, ObjectHasValue, atau `owl:hasValue`. | Tidak ada inferensi nominal aktual. | Individual biasa bukan nominal; file memiliki 9 named individual. |
| I | **BELUM ADA** | Tidak ditemukan `owl:inverseOf`. | Tidak ada inferensi arah balik aktual. | Inverse role belum tersedia. |
| Q | **BELUM ADA** | Tidak ditemukan qualified cardinality atau `owl:onClass`; cardinality biasa: 0. | Tidak ada inferensi kardinalitas aktual. | Cardinality biasa tidak diklaim sebagai qualified cardinality. |
| D | **ADA SEBAGIAN** | 36 `rdfs:range` XSD; `owl:onDatatype`/`owl:withRestrictions` tidak ditemukan. | Range datatype tersedia; tidak ada nilai baru yang dapat diklaim sebagai inferensi. | Datatype sederhana ada, datatype restriction belum ada. |

## 4. Aksioma aktual

### S — Transitive roles
Tidak ditemukan.

### R — Role hierarchy dan complex role inclusion
Hierarki:
Tidak ditemukan.
Rantai:
Tidak ditemukan.

### O — Nominals
`owl:oneOf`:
Tidak ditemukan.
ObjectHasValue:
Tidak ditemukan.
`owl:hasValue` literal (DataHasValue, bukan nominal object): **0**
DataHasValue aktual:
Tidak ditemukan.
Named individuals (bukan bukti nominal): kbr:Ayat_002_043, kbr:Ayat_002_267, kbr:Ayat_004_007, kbr:Ayat_004_011, kbr:Ayat_004_012, kbr:Ayat_004_176, kbr:Ayat_009_034, kbr:Ayat_009_035, kbr:Ayat_009_103

### I — Inverse roles
Tidak ditemukan.
Inverse dalam class expression:
Tidak ditemukan.

### Q — Qualified cardinality
Tidak ditemukan.
`owl:onClass`:
Tidak ditemukan.
Cardinality biasa (bukan qualified):
Tidak ditemukan.

### D — Datatypes
Data-property range XSD:
- `kbr:tanggalPerhitungan rdfs:range xsd:date`
- `kbr:tanggalJatuhTempo rdfs:range xsd:date`
- `kbr:tanggalMulaiMilik rdfs:range xsd:date`
- `kbr:ayahHidup rdfs:range xsd:boolean`
- `kbr:ibuHidup rdfs:range xsd:boolean`
- `kbr:haulTerpenuhi rdfs:range xsd:boolean`
- `kbr:faktaKeluargaLengkap rdfs:range xsd:boolean`
- `kbr:nisabTerpenuhi rdfs:range xsd:boolean`
- `kbr:bagianTetapSelesai rdfs:range xsd:boolean`
- `kbr:kepemilikanPenuh rdfs:range xsd:boolean`
- `kbr:kodeAyat rdfs:range xsd:string`
- `kbr:namaAset rdfs:range xsd:string`
- `kbr:kategoriBasisZakat rdfs:range xsd:string`
- `kbr:peranKeluarga rdfs:range xsd:string`
- `kbr:terjemahanIndo rdfs:range xsd:string`
- `kbr:tujuanKepemilikan rdfs:range xsd:string`
- `kbr:teksArab rdfs:range xsd:string`
- `kbr:jenisKelaminPewaris rdfs:range xsd:string`
- `kbr:beratEmasGram rdfs:range xsd:decimal`
- `kbr:nilaiBasisZakat rdfs:range xsd:decimal`
- `kbr:pengurangLainSah rdfs:range xsd:decimal`
- `kbr:nilaiRupiah rdfs:range xsd:decimal`
- `kbr:hargaEmasPerGram rdfs:range xsd:decimal`
- `kbr:nilaiZakat rdfs:range xsd:decimal`
- `kbr:biayaJenazah rdfs:range xsd:decimal`
- `kbr:nominalUtang rdfs:range xsd:decimal`
- `kbr:nilaiAlokasi rdfs:range xsd:decimal`
- `kbr:penyebutBagianTetap rdfs:range xsd:nonNegativeInteger`
- `kbr:jumlahAnakLakiLaki rdfs:range xsd:nonNegativeInteger`
- `kbr:jumlahSuami rdfs:range xsd:nonNegativeInteger`
- `kbr:jumlahSaudaraKandung rdfs:range xsd:nonNegativeInteger`
- `kbr:jumlahIstri rdfs:range xsd:nonNegativeInteger`
- `kbr:pembilangBagianTetap rdfs:range xsd:nonNegativeInteger`
- `kbr:jumlahAnakPerempuan rdfs:range xsd:nonNegativeInteger`
- `kbr:jumlahAnak rdfs:range xsd:nonNegativeInteger`
- `kbr:jumlahSaudaraRelevanIbu rdfs:range xsd:nonNegativeInteger`
Datatype restrictions: 0; facets: 0.

## 5. Static audit vs validasi OWL 2 DL vs consistency vs inference

### A. Static ontology audit
Konstruksi di atas ditentukan langsung dari RDF/XML aktual menggunakan RDFLib. Tidak ada unsur S/R/I/Q/O dan unsur D hanya berupa datatype/range sederhana.

### B. OWL 2 DL profile validation
- ROBOT: **NOT_RUN** — ROBOT executable was not found on PATH.
- OWLAPI OWL2DLProfile: **OUT_OF_PROFILE** — .

Pelanggaran OWLAPI:
- `UseOfUndeclaredDatatype`: Use of undeclared datatype: xsd:date [DataPropertyRange(<http://kbr.quran.expert/ontology#tanggalMulaiMilik> xsd:date) in OntologyID(OntologyIRI(<http://kbr.quran.expert/ontology>) VersionIRI(<null>))]
- `UseOfUndeclaredDatatype`: Use of undeclared datatype: xsd:date [DataPropertyRange(<http://kbr.quran.expert/ontology#tanggalPerhitungan> xsd:date) in OntologyID(OntologyIRI(<http://kbr.quran.expert/ontology>) VersionIRI(<null>))]
- `UseOfUndeclaredDatatype`: Use of undeclared datatype: xsd:date [DataPropertyRange(<http://kbr.quran.expert/ontology#tanggalJatuhTempo> xsd:date) in OntologyID(OntologyIRI(<http://kbr.quran.expert/ontology>) VersionIRI(<null>))]

### C. Consistency checking
- HermiT/OWLAPI full ontology: **ERROR** — java.lang.IllegalArgumentException: A SWRL rule uses a built-in atom, but built-in atoms are not supported yet.. OWL-only (SWRL rules removed in temporary memory): **ERROR** — org.semanticweb.HermiT.datatypes.UnsupportedDatatypeException: HermiT supports all and only the datatypes of the OWL 2 datatype map, see .

### D. Inference testing
Tidak dilakukan update atau penyisipan fakta ke Fuseki. File memiliki 9 named individual ayat, tetapi tidak memiliki fakta role kasus/aset/pewaris yang relevan; karena itu tidak ada inferred fact S/R/I/Q yang boleh diklaim sebagai hasil aktual. Dokumentasi `reasoning.rules`/Jena Generic Rule Reasoner bukan bukti pengujian seluruh SROIQ(D).

## 6. Pemeriksaan `xsd:date`

Kemunculan aktual `xsd:date`: **3**.
Triple/aksioma:
- `kbr:tanggalJatuhTempo rdfs:range xsd:date`
- `kbr:tanggalMulaiMilik rdfs:range xsd:date`
- `kbr:tanggalPerhitungan rdfs:range xsd:date`

Kesimpulan: 3 pelanggaran `UseOfUndeclaredDatatype` terkait `xsd:date` **berhasil direproduksi** pada file utama oleh OWLAPI.
Tidak ditemukan jenis pelanggaran profil OWLAPI lain pada proses ini.
Penyebab: OWLAPI OWL2DLProfile mendeteksi xsd:date pada range data property tanpa deklarasi datatype yang diterima oleh pemeriksaan profile.
Semantik haul: jangan mengganti otomatis ke `xsd:dateTime`. Pertahankan tanggal kalender dengan deklarasi datatype yang sesuai atau datatype restriction berbasis xsd:date; migrasi ke dateTime hanya jika zona waktu/waktu-of-day memang diperlukan, lalu uji ulang aturan haul/SWRL/Jena.

## 7. Usulan perbaikan (belum diterapkan)

Semua item berikut adalah rancangan terpisah; tidak terdapat pada OWL yang diaudit.

### P1 — unsur S
- Nama: `subKategoriAset`
- Aksioma: `TransitiveObjectProperty( :subKategoriAset )`
- Alasan/manfaat: Hierarki kategori aset untuk klasifikasi zakat; hanya transitive karena hubungan kategori-ke-subkategori memang bersifat hierarkis, bukan karena kasus memiliki aset.
- Fakta: `kategoriEmas subKategoriAset kategoriLogam; kategoriLogam subKategoriAset kategoriAsetZakat`
- Inferred fact: `kategoriEmas subKategoriAset kategoriAsetZakat`
- Risiko inkonsistensi: Jangan menerapkan property ini langsung pada instance aset atau menggantikan kategoriBasisZakat tanpa migrasi model.
- Dampak SWRL/Jena: Jena membutuhkan aturan transitive eksplisit atau reasoning OWL; SWRL 31 aturan tidak diubah.
- Estimasi tambahan: 1 aksioma

### P2 — unsur R
- Nama: `memilikiPewarisKeluarga`
- Aksioma: `ObjectProperty: memilikiPewarisKeluarga
  SubPropertyOf: memilikiPewaris`
- Alasan/manfaat: Membedakan relasi umum pewaris dari relasi pewaris keluarga tanpa membuat relasi transitif.
- Fakta: `kasusF1 memilikiPewarisKeluarga pewarisA`
- Inferred fact: `kasusF1 memilikiPewaris pewarisA`
- Risiko inkonsistensi: Jika domain/range salah, klasifikasi otomatis dapat menambah tipe yang tidak diinginkan.
- Dampak SWRL/Jena: Perlu penambahan aturan/query bila hasil subproperty ingin dipakai Jena; tidak mengubah SWRL yang ada.
- Estimasi tambahan: 1 aksioma

### P3 — unsur R
- Nama: `melibatkanAset`
- Aksioma: `ObjectProperty: memilikiAset
  SubPropertyOf: melibatkanAset`
- Alasan/manfaat: Menyatukan relasi aset pada kasus warisan/zakat di bawah relasi umum untuk query lintas domain.
- Fakta: `kasusF1 memilikiAset aset1`
- Inferred fact: `kasusF1 melibatkanAset aset1`
- Risiko inkonsistensi: Aset yang bukan objek kasus harus diberi tipe/range yang benar.
- Dampak SWRL/Jena: Subproperty OWL tidak otomatis berarti aturan Generic Rule jika model Jena tidak mengaktifkan OWL entailment.
- Estimasi tambahan: 1 aksioma

### P4 — unsur R
- Nama: `memilikiPenerimaAlokasi`
- Aksioma: `SubObjectPropertyOf( ObjectPropertyChain( :memilikiAlokasi :alokasiKepada ) :memilikiPenerimaAlokasi )`
- Alasan/manfaat: Complex role inclusion yang bermakna: dari kasus warisan ke alokasi lalu ke ahli waris, sistem mendapatkan penerima alokasi tanpa membuat relasi transitif.
- Fakta: `kasusF1 memilikiAlokasi alokasi1; alokasi1 alokasiKepada ahli1`
- Inferred fact: `kasusF1 memilikiPenerimaAlokasi ahli1`
- Risiko inkonsistensi: Jika alokasi tidak benar-benar milik kasus atau penerima bukan ahli waris, chain menghasilkan relasi yang salah.
- Dampak SWRL/Jena: Jena membutuhkan aturan chain/hierarchy eksplisit; SWRL tidak diubah.
- Estimasi tambahan: 1 aksioma

### P5 — unsur I
- Nama: `asetMilikKasus`
- Aksioma: `ObjectProperty: memilikiAset
  InverseOf: asetMilikKasus`
- Alasan/manfaat: Query dapat berjalan dari kasus ke aset dan dari aset ke kasus; ini inverse role, bukan role hierarchy.
- Fakta: `kasusF1 memilikiAset aset1`
- Inferred fact: `aset1 asetMilikKasus kasusF1`
- Risiko inkonsistensi: Data yang menyatakan dua arah berbeda dapat menambah fakta konflik secara operasional.
- Dampak SWRL/Jena: Jena membutuhkan OWL inverse entailment atau aturan eksplisit; SWRL tidak diubah.
- Estimasi tambahan: 1 aksioma

### P6 — unsur I
- Nama: `periodeUntukHaul`
- Aksioma: `ObjectProperty: memilikiPeriode
  InverseOf: periodeUntukKasus`
- Alasan/manfaat: Memungkinkan navigasi periode haul dua arah tanpa mengubah makna tanggal kalender.
- Fakta: `kasusZ1 memilikiPeriode periodeH1`
- Inferred fact: `periodeH1 periodeUntukKasus kasusZ1`
- Risiko inkonsistensi: Pastikan satu periode memang dapat dipakai banyak kasus sebelum menambah cardinality.
- Dampak SWRL/Jena: Tambahkan aturan/query inverse hanya jika konfigurasi Jena memerlukannya.
- Estimasi tambahan: 1 aksioma

### P7 — unsur O
- Nama: `JenisKonsultasi`
- Aksioma: `Class: JenisKonsultasi
  EquivalentTo: {Warisan, ZakatMal, ZakatPerdagangan}`
- Alasan/manfaat: Nominal eksplisit untuk klasifikasi konsultasi yang tertutup dan mudah dijelaskan.
- Fakta: `konsultasi1 memilikiJenis ZakatMal`
- Inferred fact: `konsultasi1 memilikiJenis ZakatMal tetap memerlukan range JenisKonsultasi; nominal class membatasi anggota yang sah`
- Risiko inkonsistensi: Open-world data dengan nilai jenis baru dapat menjadi inkonsisten bila disertai closure/cardinality.
- Dampak SWRL/Jena: Jena Generic Rule Reasoner tidak otomatis memberi seluruh semantik nominal; gunakan query/rule eksplisit.
- Estimasi tambahan: 1 aksioma

### P8 — unsur Q
- Nama: `KasusDenganSatuPeriode`
- Aksioma: `Class: KasusDenganSatuPeriode
  SubClassOf: memilikiPeriode exactly 1 PeriodeHaul`
- Alasan/manfaat: Menjamin kasus haul yang memang dimodelkan memiliki tepat satu periode, tanpa memaksa semua KasusZakat saat ini.
- Fakta: `kasusZ1 a KasusDenganSatuPeriode; memilikiPeriode periodeH1`
- Inferred fact: `kasusZ1 memenuhi pembatasan exactly 1 bila tidak ada periode kedua`
- Risiko inkonsistensi: Data kasus dengan dua periode atau tanpa periode menjadi inkonsisten hanya jika bertipe class ini.
- Dampak SWRL/Jena: Jena Generic Rule Reasoner bukan reasoner OWL DL; jangan menganggap Q diuji oleh rules Jena.
- Estimasi tambahan: 2 aksioma

### P9 — unsur D
- Nama: `TanggalHaulKalender`
- Aksioma: `DatatypeDefinition( :TanggalHaulKalender DatatypeRestriction( xsd:date xsd:minInclusive "1900-01-01"^^xsd:date xsd:maxInclusive "2100-12-31"^^xsd:date ) )`
- Alasan/manfaat: Datatype restriction dengan facet minInclusive/maxInclusive mempertahankan semantik tanggal kalender; batas tahun harus disetujui domain dan bukan pengganti sembarang dateTime.
- Fakta: `tanggalMulai "2026-01-01"^^xsd:date`
- Inferred fact: `nilai bertipe xsd:date dalam rentang yang disetujui memenuhi TanggalHaulKalender`
- Risiko inkonsistensi: Tanggal di luar rentang menjadi tidak memenuhi datatype; batas 1900–2100 harus dimigrasikan/diubah bila domain memerlukannya.
- Dampak SWRL/Jena: Perhitungan haul tetap memerlukan aturan perbandingan tanggal; Jena rule datatype support harus diuji terpisah.
- Estimasi tambahan: 1 aksioma

### P10 — unsur D
- Nama: `DeklarasiXsdDate`
- Aksioma: `<http://www.w3.org/2001/XMLSchema#date> rdf:type rdfs:Datatype`
- Alasan/manfaat: Perbaikan minimal yang mempertahankan semantik tanggal kalender dan mengatasi temuan OWLAPI UseOfUndeclaredDatatype tanpa mengubah ke dateTime.
- Fakta: `tanggalPerhitungan "2026-11-19"^^xsd:date`
- Inferred fact: `OWLAPI menerima xsd:date sebagai datatype yang dideklarasikan; perhitungan haul tetap memakai tanggal kalender`
- Risiko inkonsistensi: HermiT versi lokal tetap dapat menolak xsd:date karena hanya mendukung OWL 2 datatype map; validasi reasoner alternatif diperlukan.
- Dampak SWRL/Jena: Translator/Jena harus tetap membaca literal xsd:date; aturan haul yang membandingkan tanggal harus diuji ulang, tetapi 31 SWRL tidak diubah.
- Estimasi tambahan: 1 aksioma

## 8. Risiko dan target aksioma

Estimasi tambahan logical/domain axioms: **11**. Dengan asumsi semua nama baru memerlukan minimal **18** declaration axioms, estimasi OWLAPI menjadi **404** dari aktual 375 (konservatif; domain/range tambahan belum dihitung). Ini tetap di bawah target maksimal 500.
Risiko utama: inverse/chain dapat menghasilkan fakta tambahan yang tidak diharapkan; functional/cardinality dapat membuat data aktual inkonsisten. Transitivitas hanya diusulkan untuk hierarki kategori aset (`subKategoriAset`), bukan untuk `memilikiAset`, `memilikiPewaris`, atau `memilikiUtang`.

## 9. Kesimpulan pemenuhan persyaratan dosen

**BELUM MEMENUHI demonstrasi enam unsur SROIQ(D).** Ontologi utama validitas profil OWL 2 DL-nya **gagal** karena tiga penggunaan xsd:date belum dideklarasikan menurut OWLAPI. Terlepas dari itu, validitas formal juga tidak sama dengan kelengkapan demonstrasi S, R, O, I, Q, D. Pada file utama, hanya D dalam bentuk datatype/range sederhana yang ditemukan; lima unsur lainnya belum ada dan datatype restriction belum ada.

Identitas baseline berhasil cocok: 1.696 triples, 45 named classes, 31 SWRL rules, dan SHA-256 sesuai.
