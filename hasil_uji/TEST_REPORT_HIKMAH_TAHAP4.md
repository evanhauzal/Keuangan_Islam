# HIKMAH — laporan pengujian warisan Tahap 4 (3 Desember 2026)

**Status: implementasi Tahap 4 terverifikasi dalam cakupan terbatas, bukan fatwa.** Jalur produksi hanya memproyeksikan keputusan `FINAL` dari OWL/SWRL/Jena dan melakukan aritmetika generik. Kasus yang keputusan KB-nya belum lengkap ditahan sebagai `NEEDS_EXPERT_REVIEW` tanpa nominal.

## Ringkasan hasil

| Pemeriksaan nyata | Hasil |
|---|---|
| `python scripts/swrl_to_jena.py` | **PASS — 99/99 SWRL diterjemahkan**, 0 gagal; sumber aktif berisi **7.024 RDF triples**. Bukti: `hasil_uji/audit/TAHAP4_TRANSLATOR_LOG.txt`. |
| `docker compose ps` dan reasoning Fuseki langsung | **PASS** — Fuseki Jena 5.1.0 aktif pada `127.0.0.1:3032`; `python tests/test_reasoning.py` menghasilkan **31/31 PASS**, termasuk kasus negatif, update/retract, isolasi URI, metadata, dan cleanup. Bukti: `hasil_uji/audit/TAHAP4_REASONING_LOG.txt`. |
| `python -m unittest tests.test_tahap3d tests.test_tahap3e tests.test_tahap4 -v` | **PASS — 18/18** (6,728 s), termasuk kontrak keputusan generik, regresi kebijakan, inferensi saudara kandung/seayah live, premis negatif, sumber, nominal, dan cleanup UUID. |
| `python -m unittest tests.test_zakat tests.test_csp -q` | **PASS — 34/34** (5,615 s). |
| `python -m py_compile engine/warisan.py engine/jena_service.py scripts/extend_tahap4_knowledge.py` | **PASS**. |
| ROBOT 1.9.11 `validate-profile --profile DL` pada ontologi aktif | **PASS — OWL 2 DL profile**. Bukti: `hasil_uji/audit/TAHAP4_FULL_PROFILE.txt`. |
| HermiT atas OWL tanpa SWRL | **PASS dengan batas eksplisit** — `EXCLUDED_SWRL=99`, `OWL_ONLY_CONSISTENT=true`, `UNSATISFIABLE_NAMED_CLASSES=0`. Bukti: `hasil_uji/audit/TAHAP4_OWL_ONLY_CHECK.txt`. |
| `python -m unittest discover -s tests -p "test_*.py" -q` | **FAIL terkontrol — 137 tes: 130 PASS, 6 FAIL, 1 SKIP** (30,047 s). Enam FAIL adalah ekspektasi historis F01/F04/F05 yang sengaja tidak dipaksakan menjadi `SUCCESS`; rincian di bawah. Log utuh: `hasil_uji/audit/TAHAP4_FINAL_SUITE.txt`. |
| `tests.test_sroiq.SroiqDlInference` | **SKIP** — pustaka OWLAPI/HermiT dari instalasi Protégé 5.6.9 tidak ditemukan. Validasi ROBOT dan pemeriksaan HermiT OWL-only dijalankan terpisah, tetapi bukan pengganti bukti konsistensi gabungan OWL+SWRL. |

## Bukti keputusan saudara yang diperluas

`tests/test_tahap4.py` memakai Fuseki nyata, bukan mock, untuk dua komposisi individual dengan harta bersih Rp120:

| Komposisi tertutup | Keputusan KB | Nominal final |
|---|---|---|
| 1 saudara kandung laki-laki + 2 saudara kandung perempuan | WR59A–WR59D; `RESIDUE_WEIGHTED`, bobot 2:1 | Rp60 / Rp30 / Rp30 |
| 1 saudara seayah laki-laki + 2 saudara seayah perempuan | WR60A–WR60D; `RESIDUE_WEIGHTED`, bobot 2:1 | Rp60 / Rp30 / Rp30 |

Kedua hasil berstatus `SUCCESS`, metode `ashabah`, seluruh trace keputusan berstatus `FINAL` dan mempunyai sumber. Setelah kalkulasi, `ASK { <case_uri> ?p ?o }` bernilai false. Jika `kondisiNenekSudahDiverifikasi=false`, marker kasus final tidak terbentuk, hasil bukan `SUCCESS`, dan tidak ada `pembagian`.

## Enam kegagalan suite yang dipertahankan

| Tes lama | Hasil aktual yang aman | Alasan |
|---|---|---|
| `test_api.APITests.test_aul_radd` | F07 aul lulus; iterasi F05 berhenti pada `NEEDS_EXPERT_REVIEW`. | Radd dengan pasangan belum mempunyai kebijakan penerima final. |
| `test_warisan.IntegrationLanjutan.test_F01` | `NEEDS_EXPERT_REVIEW`, tanpa nominal. | Ibu+ayah tanpa pasangan/anak masih mempunyai perbedaan kebijakan residu/radd. |
| `test_warisan.IntegrationLanjutan.test_F04` | `NEEDS_EXPERT_REVIEW`, tanpa nominal. | Ayah+putri belum mempunyai keputusan prioritas residu final yang disahkan. |
| `test_warisan.IntegrationLanjutan.test_F05` | `NEEDS_EXPERT_REVIEW`, tanpa nominal. | Keikutsertaan pasangan dalam radd KHI 193 belum disahkan. |
| `test_warisan.IntegrationLanjutan.test_advanced_hijab_and_rounding` | Subkasus yang bergantung F05 tetap review. | Tidak memakai pembulatan untuk menyamarkan keputusan hukum yang belum final. |
| `test_warisan.IntegrationLanjutan.test_legacy_opt_in` | Mode `extended=True` tetap review untuk F05. | Flag kompatibilitas tidak boleh mengaktifkan keputusan hukum Python lama. |

Perilaku aman F01/F04/F05 juga diuji positif oleh `tests.test_tahap3d.Tahap3DLive.test_f01_f04_f05_evidence_without_unapproved_nominals` dan `test_api_policy_review_never_leaks_nominal`. Ekspektasi lama sengaja tidak diubah agar selisih kebijakan tetap terlihat.

## Kesimpulan validasi

- **PASS:** penerjemahan seluruh 99 SWRL, reasoning live, keputusan generik, aritmetika, sumber/provenance, isolasi kasus, cleanup, OWL 2 DL profile, dan konsistensi OWL-only.
- **FAIL yang diketahui:** enam assertion historis masih meminta `SUCCESS` untuk F01/F04/F05 atau turunannya; keluaran produk sekarang sengaja fail-closed.
- **SKIP:** satu uji opsional OWLAPI/HermiT berbasis instalasi Protégé lokal.
- **Tidak diklaim:** konsistensi lengkap gabungan OWL+SWRL, kelengkapan hukum seluruh faraid, atau validasi pakar/fatwa.

Keterbatasan lengkap tercatat di `hasil_uji/audit/REMAINING_LIMITATIONS_TAHAP4.md`.
