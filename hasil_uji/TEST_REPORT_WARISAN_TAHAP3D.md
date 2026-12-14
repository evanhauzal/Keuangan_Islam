# HIKMAH — laporan pengujian Tahap 3D (2 Desember 2026)

**Hasil parsial.** Enam tes lama tetap FAIL secara terbuka karena expected nominal F01/F04/F05 belum sejalan dengan kebijakan KHI yang divalidasi. Ini bukan pengesahan hukum AI. Alasan per tes: `hasil_uji/audit/REGRESSION_ANALYSIS_TAHAP3D.md`; ledger sumber/alternatif: `hasil_uji/audit/LEGAL_POLICY_DECISIONS_TAHAP3D.md`.

| Eksekusi aktual | Hasil |
|---|---|
| Baseline `python scripts/swrl_to_jena.py`, `python tests/test_reasoning.py`, `python -m unittest discover -s tests -p 'test_*.py' -q` | 80/80 translasi; 31/31 reasoning; **119: 112 PASS, 6 FAIL, 1 SKIP**. Full output `hasil_uji/audit/TAHAP3D_BASELINE_SUITE.txt`. |
| Sesudah WR52 dan syarat ibu penghubung meninggal, `python scripts/swrl_to_jena.py` dan `docker compose up -d --force-recreate` | RDF/XML parsed **5.635 triples**, 81/81 aturan diterjemahkan, 0 gagal; Fuseki live terpasang. |
| `python tests/test_reasoning.py` sesudah perubahan | **31/31 PASS**, seluruh tes UUID/cleanup baseline berhasil. |
| `python -m unittest tests.test_tahap3d -v` (final 5 tes juga dijalankan dengan `-q`) | **5/5 live PASS** termasuk SPARQL F01/F04/F05, WR52 positif KHI vs klasik/ibu hidup negatif, FastAPI review tanpa nominal, dan nominal ID. |
| `python -m unittest discover -s tests -p 'test_*.py' -q` sesudah perubahan | **124: 117 PASS, 6 FAIL, 1 SKIP**; ~30,4 s. FAIL: `test_api.test_aul_radd`, `test_warisan.IntegrationLanjutan.test_F01`, `test_F04`, `test_F05`, `test_advanced_hijab_and_rounding`, `test_legacy_opt_in`. SKIP `tests.test_sroiq.SroiqDlInference` karena instalasi Protégé opsional. Log `hasil_uji/audit/TAHAP3D_FINAL_SUITE.txt`. |
| Subset live Tahap 2/3C/3D, zakat/CSP, API zakat/CSP (setelah menambah `tests` ke import path untuk `test_api.py`) | **65/65 PASS**. Invokasi pertama tanpa import path menghasilkan **2 ImportError** `test_csp` dalam `test_api.py` (bukan hasil tes domain); invokasi diperbaiki dan PASS. |
| `python -m audit.probe_tahap3d` | `hasil_uji/audit/TAHAP3D_F_CASES_LIVE.json`: F01 WR11/12, F04 WR06/09/12, F05 WR01/09/17/15; F05 tidak WR50; semua status review tanpa nominal; UUID dibersihkan. |
| ROBOT `validate-profile --profile DL` pada OWL lengkap | PASS, `hasil_uji/audit/TAHAP3D_FULL_PROFILE.txt`. |
| HermiT (OWLAPI) `audit/Tahap3COwlOnlyCheck.java` pada 81 SWRL **dikecualikan sementara** | `OWL_ONLY_CONSISTENT=true`, `UNSATISFIABLE_NAMED_CLASSES=0`; **OWL+SWRL belum terbukti konsisten**. |

**Nominal individual tambahan yang teruji live:** satu putri Rp120 dari harta Rp120 (radd tanpa pasangan WR09/15/17/50, KHI 176/193); harta Rp720 dengan istri+ibu+ayah+2 putra+2 putri → ID `p0..p6`: **90, 120, 120, 130, 130, 65, 65**; total tepat 720, bobot putra:putri 2:1 dari metadata WR07 dan bagian pasangan/orang tua dari KHI 176–180. Fakta jumlah putri dipalsukan → `INFERENCE_CONFLICT`, tidak ada nominal. Tidak ada bagian negatif, pembagian ganda atau hilang total pada kasus sukses yang diuji. Basis lama F02/F03/F06/F07/F08 dan zakat/CSP tetap lulus; F05 Rp1 masih aman review, bukan bukti bug pembulatan.

**Batas:** saudara WR18–38, cucu WR39–43, kakek WR19/45, nenek WR44/51 tetap kandidat. WR52 hanya merekam KHI 185 yang dipilih dan meminta review (tanpa nominal); kebijakan fikih klasik dipisahkan. Review hukum F01/F04/F05 dan prioritas kerabat kompleks belum disahkan. Masih ada pengambilan keputusan hukum di Python dan keterbatasan reasoner, didokumentasikan di `hasil_uji/audit/HARDCODE_AUDIT_TAHAP3D.md` dan `hasil_uji/audit/OWL2DL_VALIDATION_TAHAP3D.md`. Matriks saat ini: `hasil_uji/audit/FARAID_COVERAGE_MATRIX_TAHAP3D.md` dan `hasil_uji/audit/FARAID_CASE_MATRIX_TAHAP3D.md`.
