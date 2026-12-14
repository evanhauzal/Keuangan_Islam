# Matriks kasus Tahap 3D — fakta, kontrol, dan bukti

| Kasus | Jena live dan kontrol negatif | Output dan tes |
|---|---|---|
| F01 (ibu+ayah), F04 (ayah+putri), F05 (istri+putri) | WR11/12; WR06/09/12; WR01/09/17 + WR15 tetapi tanpa WR50. Masing-masing data saudara hilang → tidak lengkap; semua URI ditarik dan ASK pascahapus `false`. | Review tanpa nominal; `tests.test_tahap3d.Tahap3DLive.test_f01_f04_f05_evidence_without_unapproved_nominals`, `audit/TAHAP3D_F_CASES_LIVE.json`. |
| Suami+ibu+ayah dan istri+ibu+ayah (F02/F03) | WR49A/B hanya bila metadata dan keluarga terverifikasi; tanpa kebijakan KHI (`SUNNI_KLASIK_REVIEW`) tidak boleh final. | 60/20/40 dan 30/30/60 (120 jt); regresi 3C dan tes negatif 3D. |
| Satu putri (baru diuji final ID) | WR09, WR17, WR15, WR50; kebijakan berbeda → review. | Nominal 120 untuk putri p0 (120 harta bersih); `test_single_daughter_radd_individual`. |
| Istri+ibu+ayah+2 putra+2 putri (baru diuji final ID) | WR01/05/06/07; 2:1 dari metadata OWL; count satu putri dipalsukan → `INFERENCE_CONFLICT`. | Harta 720 → 90/120/120/130/130/65/65 = 720; `test_son_daughter_parent_spouse_2_to_1_individual`. |
| Cucu putri melalui anak putri yang meninggal | Input `melalui_anak_id` menunjuk ibu (`AnakPerempuanPewaris`) tercatat dan meninggal lebih dahulu; pilihan `KHI_PASAL185_REVIEW` → WR52. `SUNNI_KLASIK_REVIEW` atau ibu masih hidup → tidak WR52. Kebijakan kosong, ibu berganti putra atau ID tidak dikenal ditolak; garis putra tidak terinferensi. | REVIEW tanpa nominal; `test_maternal_line_grandchild_requires_explicit_review_policy`. |
| Saudara kandung, seayah, seibu | WR36/38 ma'al ghair/hijab; WR32 tunggal seayah; WR27 tunggal seibu; WR33 dua saudari seayah **kolektif**; kontrol anak hidup/ayah/negasi tersedia pada tes 2/3C. | KANDIDAT; tidak ada nominal. |
| Cucu garis putra, kakek, nenek | WR39–43 silsilah; WR45 kakek/putra vs ayah hidup; WR44 satu nenek, WR51 dua nenek dengan ibu tidak hidup vs hidup. | KANDIDAT; kontrol positif/negatif live pada `tests/test_tahap2.py` dan `tests/test_tahap3c.py`. |
| Aul/radd, pembulatan, metadata dan konflik | F07 5/4 → WR14; F06/F08 WR50; tanpa penerima radd → `INSUFFICIENT_KNOWLEDGE`; Jena konflik Aul+Radd/snapshot berubah → `INFERENCE_CONFLICT`. | Final hanya kasus tervalidasi. F05 Rp1 tetap review, tidak memaksa rounding tanpa kebijakan. |
| API/CSP/zakat dan isolasi UUID | `tests.test_api`/`tests.test_csp`/`tests.test_zakat` lulus kecuali test API gabungan F05; API baru KHI 185 menghasilkan review tanpa nominal. UUID semua kasus probe dibersihkan. | Run lengkap **124: 117 PASS/6 FAIL/1 SKIP**, 31/31 reasoning; log `audit/TAHAP3D_FINAL_SUITE.txt`. |

Semua contoh final yang baru memakai [KHI 176–180 dan 193](https://bphn.go.id/data/documents/perkawinan.pdf); WR52 hanya marker [KHI 185](https://bphn.go.id/data/documents/perkawinan.pdf) untuk pemeriksaan ahli, bukan expected nominal. Alternatif F01/F04/F05 di `LEGAL_POLICY_DECISIONS_TAHAP3D.md` bukan putusan HIKMAH.
