# Laporan pengujian warisan Tahap 3 — 2 Desember 2026

**Hasil parsial, bukan klaim seluruh faraid selesai.** OWL Tahap 2 tetap sumber aktif, kini ditambah metadata bagian awal. Docker Desktop semula tidak aktif (suite pertama timeout 120 detik); setelah dijalankan dan `docker compose up -d --force-recreate`, pengujian Fuseki nyata berhasil. Baseline Tahap 2 **100 PASS, 0 FAIL, 1 SKIP** adalah hasil historis, bukan hasil Tahap 3.

| Eksekusi aktual | Hasil | Batas |
|---|---|---|
| `python -m unittest discover -s tests -p 'test_*.py' -q` (ulang akhir dengan Fuseki) | **112 tests: 101 PASS, 10 FAIL, 1 SKIP**; 26,5 detik | Sepuluh kegagalan adalah expected historis yang meminta `SUCCESS` pada kasus yang kini ditahan: `test_api.test_aul_radd`; `test_warisan.IntegrationLanjutan.test_F01`, `F02`, `F03`, `F05`, `F06`, `F08`, `test_advanced_hijab_and_rounding`, `test_legacy_opt_in`, `test_missing_radd_recipient_rejected`. Expected **tidak diubah**. Skip opsional HermiT Protégé tidak lengkap. |
| `python -m unittest tests.test_tahap3 -q` | **11 PASS** termasuk 3 live Fuseki, API/CSP, lineage & metadata negatif | Cakupan keluarga inti sempit |
| `python -m unittest tests.test_tahap3.LiveTahap3 -v` | **3/3 PASS** (ulang setelah penambahan API/CSP) | SPARQL positif-negatif metadata, isolasi UUID, nominal ID, cleanup |
| `python -m unittest tests.test_tahap3 tests.test_tahap2.FusekiTahap2 -q` | **17 PASS** | WR27/32/36–38 dan WR44 live; kandidat bukan final |
| `python tests/test_reasoning.py` | **31/31 PASS** | Jena nyata, termasuk zakat, negatif, retraction dan cleanup |
| `python -m unittest tests.test_zakat -q`; `python -m unittest tests.test_csp -q` | **30 PASS**; **4 PASS** | Regresi modul zakat/CSP |
| `node --check frontend/warisan-individual.js` | PASS | Tidak setara tes interaksi browser |
| `python scripts/swrl_to_jena.py` | **75/75** tanpa gagal | Baseline 31 aturan tetap identik (uji statis PASS). Tidak ada aturan SWRL baru. |
| RDF parse; ROBOT full source DL | **5.221 triples**, profil **PASS** | `hasil_uji/audit/TAHAP3_FULL_PROFILE.txt` |
| HermiT OWL-only; HermiT OWL + SWRL | exit 0 OWL-only; ERROR pada SWRL built-in | OWL+SWRL konsisten/unsatisfiable lengkap **belum dibuktikan**; detail `hasil_uji/audit/OWL2DL_VALIDATION_TAHAP3.md` |

## Bukti end-to-end terbatas

- Fakta individual lengkap (istri ID `w1`, putra ID `s1`, aset uang Rp120, tanpa kewajiban atau kerabat lain), disertai seluruh count dan penanda absence eksplisit: **Fuseki → SPARQL → engine → FastAPI** menghasilkan `SUCCESS`, `pembagian_individual`: `w1` **1/8, Rp15**, `s1` **7/8, Rp105**. Panggilan `/api/csp/distribusi-aset` untuk kasus itu menghasilkan `OPTIMAL`/`FEASIBLE` dengan dua total **15 dan 105**. Tanpa `jumlahIstri` eksplisit: tidak final; jika count istri berlawanan: `INFERENCE_CONFLICT`. Kerabat di luar keluarga inti tidak masuk jalur ini.
- Kasus agregat istri + putra, harta bersih Rp140: Jena menginferensi WR01/07; SPARQL membaca kelas dan metadata OWL; pembulatan menjadi istri **Rp17**, putra **Rp123**. Kasus kedua tanpa istri tidak menginferensi WR01. Query sesudah cleanup `ASK { ?s ?p ?o FILTER (STRSTARTS(STR(?s), STR(<urn:hikmah:case:>))) }` menghasilkan **false** setelah uji; tidak ada subject kasus sementara tertinggal ketika diperiksa.
- `engine/jena_service.py` membaca metadata hanya dari **class terinferensi** (`?class k:pembilangBagianHukum ?pembilang ...`), bukan mengeksekusi seluruh OWL 2 DL di Jena. `FIXED` Python masih memuat daftar expected class dan kode rule, **belum bebas semua hardcode keputusan**; lihat audit hardcode.
- API menolak `pembagian_individual` yang diselundupkan klien (`INVALID_INPUT`); CSP hanya dipanggil ulang server setelah `SUCCESS`.

## Batas yang menghalangi kriteria selesai penuh

1. Cucu, kakek, nenek, saudara kandung/seayah/seibu hanya kandidat/hijab; jalur cucu kini memverifikasi ayah dan generasi tetapi tidak final. Kolektif, ashabah ma'al ghair, kakek bersama saudara, KHI pengganti, serta keputusan radd/umariyatain belum memiliki dasar prioritas final yang disahkan. Tidak ada nominal untuk kasus tersebut.
2. Sepuluh expected test Tahap 2 masih menganggap keputusan yang kini ditahan sebagai `SUCCESS`. Gagal secara eksplisit dan perlu revisi **berdasarkan keputusan pakar hukum**, bukan sekadar mengganti expected agar lulus.
3. Audit hukum dan sumber fikih selain KHI belum diverifikasi pakar; perbedaan KHI/mazhab tidak diputuskan oleh AI. OWL-only HermiT bukan validasi OWL+SWRL. Seluruh kombinasi ahli waris yang diminta belum diuji.
4. Frontend HTML dimuat (`TestClient` HTTP 200) dan JavaScript valid secara sintaks; pengujian browser interaktif nyata **belum dilakukan**.

Status Tahap 3 keseluruhan **PARTIALLY_SUPPORTED**. Jangan gunakan keputusan prototipe sebagai fatwa.
