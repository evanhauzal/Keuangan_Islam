# Validasi Tahap 2 — 1 Desember 2026

**Berkas aktif:** `HIKMAH_SROIQD_Warisan_Tahap2.owl`; IRI `http://kbr.quran.expert/ontology` dan vocabulary `http://kbr.quran.expert/ontology#`.

SHA-256 OWL hasil kedua repair: `7AF61F91A88494E8D1DE2727EF73D531BD845AB8F8DB146375B6A0130740723A`; sumber sebelum repair pertama (backup): `C51A91D232F06E73910BE1472D3C08EE75821579A8FA7D0007F930439971FF77`; hasil repair pertama, sebelum perbaikan tipe literal (backup kedua): `B6C045FAF73543F684AB099DCD6B5B76047E1D5976F60C5674DA528CE18C1A9C`.

| Pemeriksaan | Hasil aktual | Bukti |
|---|---|---|
| RDF/XML parse | PASS | `python audit/tahap2_validation.py`; 5.179 triples setelah perbaikan serialisasi |
| SWRL | 75 label unik, 75 berhasil diterjemahkan; 31 aturan baseline menghasilkan teks Jena identik | `python scripts/swrl_to_jena.py`, `tests/test_tahap2.py` |
| OWL 2 DL seluruh sumber | **PASS** dengan ROBOT 1.9.8 `validate-profile --profile DL` | `hasil_uji/audit/TAHAP2_FULL_PROFILE.txt` |
| OWL 2 DL OWL-only | **PASS** | `hasil_uji/audit/TAHAP2_OWL_ONLY_PROFILE.txt` |
| Konsistensi HermiT OWL-only | Perintah `robot reason --reasoner HermiT` exit 0; **bukan konsistensi SWRL** | `hasil_uji/audit/TAHAP2_OWL_ONLY_CONSISTENCY.txt` |
| HermiT + seluruh SWRL | **ERROR**: dicoba; HermiT/ROBOT menolak built-in SWRL (`A SWRL rule uses a built-in atom, but built-in atoms are not supported yet.`); tidak boleh diklaim konsisten secara penuh | perintah `robot reason --reasoner HermiT --input HIKMAH_SROIQD_Warisan_Tahap2.owl` |
| Unsatisfiable named classes | **NOT_VERIFIED**: `robot reason` berhasil, tetapi tidak ada ekspor daftar kelas unsatisfiable | perlu OWLAPI `getUnsatisfiableClasses()` |

## Pelanggaran dan perbaikan

Percobaan awal ROBOT terhadap OWL 5.123 triples gagal memuat sumber: `Cannot translate SWRL Atom I-Object ... swrl#argument1 Triple not found`. Audit RDF menemukan **14 atom blank-node SWRL digunakan lebih dari sekali** dalam RDF lists. `audit/repair_shared_atoms.py` menggandakan *node* atom tersebut untuk setiap pemakaian berikutnya, mempertahankan predicate/argument/body/head; tidak mengubah kesimpulan aturan. Sumber asli dibackup di `audit/backups/tahap2-pre-integration/HIKMAH_SROIQD_Warisan_Tahap2.owl`. Sesudah perbaikan, ROBOT memuat OWL lengkap dan memberi **PASS**. Triple bertambah 56 karena duplikasi struktur atom, bukan aturan baru. OWL asli tidak dihapus atau dimaterialisasi.

Setelah Fuseki tersedia, audit live menemukan **17 premis count pada WR27–WR31** memakai literal `"false"^^xsd:boolean` untuk properti `jumlah*`; fakta numerik `0` tidak akan cocok. `audit/repair_count_literals.py` membackup sumber pasca-perbaikan atom ke `audit/backups/tahap2-pre-integration/HIKMAH_SROIQD_Warisan_Tahap2.after-atom-repair.owl`, lalu mengubah tepat 17 premis menjadi `"0"^^xsd:integer` tanpa menambah fakta nol atau mengubah head. Full ROBOT DL profile **PASS** lagi sesudah perubahan; WR27 positif/negatif pada Fuseki live **PASS**. Perbaikan ini teknis pada aturan yang sebelumnya tidak bisa menembak dari data count bertipe numerik, bukan pengesahan seluruh fikih saudara.

Perbandingan terhadap baseline 31 SWRL di `hasil_uji/audit/TAHAP2_DIFF.json`: seluruh Class, Object Property, Data Property, Individual, SWRL, SubClassOf, Domain, Inverse yang diperiksa tetap ada; **tiga `rdfs:range xsd:date` lama berubah** pada ontologi baru. Tidak dikembalikan otomatis: perbedaan semantik tanggal zakat perlu audit terpisah. Tidak ditemukan `KasusKonsultasi subClassOf PiutangDagangLancar` di sumber aktif; tidak dilakukan perbaikan spekulatif.

SROIQ(D) teramati dalam RDF: `subKategoriAset` transitive (S), `memilikiAset subPropertyOf melibatkanAset` (R), `owl:oneOf`/nominal `PedomanZakatMal` (O), inverse `asetMilikKasus` (I), restriction `KasusWarisan memilikiPewaris exactly 1 Pewaris` (Q), dan restriction datatype `AsetBernilaiPositif` (D). **Jena Generic Rules hanya menjalankan aturan yang diterjemahkan dan hierarki subclass eksplisit**, bukan otomatis menjamin entailment property chain, cardinality, nominal, inverse atau datatype restriction OWL 2 DL.

Ulangi: `python audit/tahap2_validation.py`; diperlukan `java` dan `robot-1.9.8.jar` pada lokasi yang dipakai script. Full-profile yang diperbaiki di `hasil_uji/audit/TAHAP2_FULL_PROFILE.txt`.
