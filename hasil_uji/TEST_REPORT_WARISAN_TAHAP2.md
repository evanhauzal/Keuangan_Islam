# Laporan pengujian warisan Tahap 2 — 1 Desember 2026

**Batas hasil:** integrasi struktural dan jalur aman individual berjalan; **belum** menyelesaikan atau mengesahkan semua faraid. Setelah Docker Desktop dinyalakan pengguna, Fuseki 5.1.0 dimulai melalui `docker compose up -d` dan pengujian nyata dilaksanakan. Perhitungan *final* untuk kerabat baru tetap ditahan.

| Eksekusi aktual | PASS | FAIL/ERROR | SKIP / catatan |
|---|---:|---:|---|
| **Setelah perbaikan 17 premis count**: `python -m unittest discover -s tests -p 'test_*.py' -q` | **100** | **0** | **1** kelas Protégé/HermiT tidak lengkap; total 101 test |
| **Setelah perbaikan count**: `python tests/test_reasoning.py` | **31/31 kasus** | 0 | 0 |
| `python -m unittest tests.test_tahap2 -v` setelah perbaikan | **17** | **0** | **0**; termasuk WR27, WR32, WR36→38, WR44, WR46–48, cleanup/isolation |
| `python -m unittest discover -s tests -p 'test_*.py' -q` (rerun dengan Fuseki) | **95** | **0** | **1** kelas `tests.test_sroiq.SroiqDlInference` (jars Protégé 5.6.9 tidak ditemukan); total 96 test |
| `python tests/test_reasoning.py` (live Fuseki) | **31/31 kasus** | 0 | 0; retraction, metadata dan isolasi URI berhasil |
| `python -m unittest tests.test_tahap2.FusekiTahap2 -v` | **2/2** | 0 | 0; WR44 positif/negatif, cleanup dan isolasi dua kasus |
| `python -m scripts.demo_tahap2` (live SPARQL) | 2 kontrol query + cleanup | 0 | respons riil di bawah |
| FastAPI `TestClient`: `/api/health`, `/api/warisan`, `/api/csp/distribusi-aset` dengan kasus individual WR44 | 3 respons sesuai | 0 | `NEEDS_EXPERT_REVIEW`, tanpa nominal atau alokasi CSP |
| `python -m unittest tests.test_warisan.UnitWarisan tests.test_zakat.UnitZakat tests.test_tahap2 -q` (rerun akhir) | 29 | 0 | 2 test Fuseki skip (1 kelas); total 31 |
| `python -m unittest tests.test_tahap2 -q` (sebelum tambahan test baseline) | 6 | 0 | 2 test Fuseki skip (1 kelas) |
| `python -m unittest tests.test_warisan.UnitWarisan tests.test_zakat.UnitZakat tests.test_csp.CSPTests tests.test_tahap2 -q` (sebelum Docker dinyalakan) | 27 | 1 error setup CSP | tidak ada Fuseki saat itu; **rerun suite penuh lulus** |
| `python -m unittest discover -s tests -p 'test_*.py' -q` (sebelum Docker dinyalakan) | tidak tuntas | timeout setelah 120 detik | **rerun suite penuh lulus** |
| `python scripts/swrl_to_jena.py` | 75 aturan | 0 translasi gagal | parse dan translasi, **bukan** reasoning Jena |
| `python audit/tahap2_validation.py` | parse/diff, OWL-only ROBOT DL PASS; HermiT reason exit 0 | 0 pada subset ini | sumber lengkap divalidasi terpisah |
| `python audit/repair_shared_atoms.py` | full ROBOT OWL 2 DL PASS sesudah repair | awal gagal parser (14 atom dibagi) | lihat `hasil_uji/audit/TAHAP2_FULL_PROFILE.txt` |
| `robot reason --reasoner HermiT` pada OWL lengkap | 0 | ERROR built-in SWRL tidak didukung | konsistensi penuh **belum terbukti** |
| `PROTEGE_HOME=.../Protege-5.2.0`, `HIKMAH_ONTOLOGY=...Tahap2.owl python -m unittest tests.test_sroiq -v` (opsional, terpisah) | 0 | ERROR setup: jar `gnu.trove.map.hash.THashMap` tidak tersedia | `CalendarDatatypeMigration` 2 test berjalan; 6 test SROIQ DL tidak dieksekusi; log `tahap2-sroiq-live.log` |

Output setelah perbaikan count: `%LOCALAPPDATA%/Temp/opencode/tahap2-full-live-after-repair.log`, `tahap2-reasoning-after-repair.log`, dan `tahap2-newtests-live.log`. Percobaan opsional menggunakan Protégé 5.2.0 yang tidak lengkap **gagal**, tidak disembunyikan; suite utama tanpa env tersebut tetap lulus dengan satu skip. Catatan sebelum Docker dinyalakan tetap disimpan sebagai jejak, bukan kegagalan terkini. File yang diubah tercatat di `CHANGELOG_WARISAN_TAHAP2.md`.

## SPARQL dan bukti

Query yang diimplementasikan (`engine/jena_service.py`): `SELECT DISTINCT ?relative ?class WHERE { <urn:hikmah:case:UUID> k:memilikiKerabatKandidat ?relative . ?relative a ?class }`. Template `queries/warisan_individual.rq`. **Bukti live** (`python -m scripts.demo_tahap2`):

```sparql
PREFIX k: <http://kbr.quran.expert/ontology#>
SELECT DISTINCT ?relative ?class WHERE {
  <urn:hikmah:case:86f70244ca0d4815a830bdb72e88ec63> k:memilikiKerabatKandidat ?relative .
  ?relative a ?class . FILTER (?class = k:BagianNenekSeperenamKandidat)
}
```

Respons `?relative=urn:hikmah:case:86f70244ca0d4815a830bdb72e88ec63:kerabat:nenek1`, `?class=http://kbr.quran.expert/ontology#BagianNenekSeperenamKandidat` (**1 binding**). Query kontrol negatif pada kasus `d981787cbda3484ca0effe8537e54ab0`, tanpa `kondisiNenekSudahDiverifikasi`, menghasilkan **0 binding**. Sesudah `delete_case`, `ASK { <case> ?p ?o }` = `false` untuk kedua kasus. Ini adalah **kandidat**, bukan hak final.

Respons API live terhadap sampel yang sama: `GET /api/health` → `{'status':'OK','fuseki':true}`; `POST /api/warisan` → HTTP 200, status `NEEDS_EXPERT_REVIEW`, klasifikasi nenek ditemukan, **tanpa `pembagian`**; `POST /api/csp/distribusi-aset` → HTTP 200, `NEEDS_EXPERT_REVIEW`, **tanpa `alokasi`**. Pengujian ini menggunakan `TestClient` lokal terhadap Fuseki live, bukan HTTP dari browser eksternal.

Pemeriksaan sesudah seluruh regresi: `ASK { ?s ?p ?o FILTER (STRSTARTS(STR(?s), STR(<urn:hikmah:case:>))) }` melalui Fuseki menghasilkan `false`: tidak ada subject kasus sementara yang tertinggal pada dataset saat diperiksa.

## Audit legal / batas teknis

Sumber OWL lama yang terhapus sebelum sesi tidak disentuh; pembanding yang tersedia adalah baseline backup 31 aturan. **31/31 aturan baseline ditranslasikan identik**. Tidak ada berkas sumber 56 aturan sebelumnya untuk pembandingan aksioma penuh: klaim 56 aturan berdasarkan laporan Tahap 2, bukan verifikasi diff terhadap file 56. Tiga range `xsd:date` baseline tidak lagi ada di Tahap 2; dampak kompatibilitas OWL/haul harus direview. OWL-only HermiT sukses bukan pembuktian konsistensi SWRL bersama data kasus. Unsatisfiable classes belum diperiksa terpisah. Jena Generic Rules bukan reasoner SROIQ(D) dan tidak membuktikan legalitas keputusan.

Perhitungan agregat lama masih menyimpan mapping pecahan hukum dalam `engine/warisan.py` (`FIXED`, ibu, radd, umariyatain). Migrasi angka hukum ke metadata KB **belum dilakukan**: gunakan hanya cakupan lama yang terbatas, tidak perluas ke kerabat baru. `Bagian*` individual, 1/3 atau 2/3 kolektif, kandidat nenek/kakek, ashabah ma'al ghair, ahli waris pengganti, harta bersama dan wasiat tetap bukan nominal final. Kebijakan radd, kakek bersama saudara, musytarakah, akdariyah dan perbedaan KHI/mazhab memerlukan pakar; lihat `hasil_uji/audit/FARAID_COVERAGE_MATRIX.md` dan premis lengkap `hasil_uji/audit/TAHAP2_RULE_AUDIT.md`.

**Temuan live & koreksi:** semula 17 premis WR27–WR31 menguji `"false"^^xsd:boolean` untuk `jumlah*` sehingga tidak match dengan fakta count integer. Setelah backup dan `audit/repair_count_literals.py`, dipakai `"0"^^xsd:integer`; `jena/reasoning.rules` diregenerasi dan Fuseki direcreate. Tes live WR27 negatif-positif serta regresi 101 test membuktikan koreksi teknis ini pada premis sempit, **bukan** seluruh kombinasi faraid.

## Cara menjalankan / demo

1. Jalankan Docker Desktop; `docker compose up -d` (mount OWL Tahap 2 + rules baru); periksa `GET /api/health`.
2. `python scripts/swrl_to_jena.py` setelah mengubah OWL; restart Fuseki agar aturan dimuat ulang.
3. `python -m unittest discover -s tests -p 'test_*.py' -q`, `python tests/test_reasoning.py` dan `python -m scripts.demo_tahap2` untuk reproduksi bukti query hidup.
4. `uvicorn backend.main:app --reload`; buka `/warisan.html`. Form individual di bagian bawah untuk eksplorasi klasifikasi; CSP hanya untuk hasil agregat `SUCCESS`.
5. Data demo individual: pewaris laki-laki, aset uang 120, kewajiban 0; nenek dari ibu `id=nenek1`, perempuan, hidup, nasab benar, tanpa penghalang; `faktaSilsilahLengkap=true`, `ibuHidup=false`, `jumlahNenekPenerimaLayak=1`, `kondisiNenekSudahDiverifikasi=true`. Target inferensi WR44 ialah `BagianNenekSeperenamKandidat` **tanpa nominal**. Hapus verifikasi nenek sebagai kontrol negatif. Sampel terkode ada di `tests/test_tahap2.py`.
