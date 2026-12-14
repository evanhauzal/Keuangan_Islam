# Cakupan faraid Tahap 3D — hasil aktual, bukan fatwa

Status **FINAL terbatas** mensyaratkan keluarga inti lengkap, tidak ada kerabat luar cakupan/penghalang yang tidak diverifikasi, kesimpulan Jena dan metadata bagian valid, serta kebijakan KHI yang didukung. **KANDIDAT** tidak menghasilkan nominal. Semua 81 SWRL diterjemahkan; cuma satu baru (WR52) dan **tidak** memfinalkan hak. Bukti pengujian: `TEST_REPORT_WARISAN_TAHAP3D.md`, `hasil_uji/audit/TAHAP3D_F_CASES_LIVE.json`.

| Kelompok | Aturan/kelayakan live | Nominal/status & sumber |
|---|---|---|
| Suami/istri, ibu/ayah bersama putra, putra dan putri | WR01–08; porsi pasangan/orang tua KHI 176–180; bobot putra:putri WR07. | FINAL terbatas, contoh **720** → istri 90, ibu 120, ayah 120, putra p3/p4 masing-masing 130, putri p5/p6 masing-masing 65 (`test_son_daughter_parent_spouse_2_to_1_individual`). |
| Putri tunggal, tanpa ahli waris lain yang relevan | WR09, WR15, WR17, WR50 KHI 176/193; penerima radd dari KB. | FINAL terbatas nominal individual **120** untuk `p0`, `test_single_daughter_radd_individual`. Saudara/kerabat yang tidak diketahui tidak boleh diasumsikan tidak ada. |
| Umariyatain, radd tanpa pasangan, aul | WR49A/B, WR15/50, WR14, bagian WR02–06/09–10/16. | FINAL terbatas F02/F03/F06/F07/F08 sesuai 3C; metadata/recipient konflik → bukan final. |
| F01 ibu+ayah tanpa anak/pasangan | WR11/WR12; Pasal 177–178/193 berpotensi berbeda dari expected klasik. | `NEEDS_EXPERT_REVIEW`, test F01 tetap FAIL. |
| F04 ayah+putri tanpa putra | WR06/09/12; bagian awal 2/3; residu belum disepakati. | `NEEDS_EXPERT_REVIEW`, F04 tetap FAIL. |
| F05 istri+putri | WR01/09/17/15; tanpa WR50; radd dengan pasangan tidak divalidasi. | `NEEDS_EXPERT_REVIEW`, F05 serta API/rounding/opt-in tetap FAIL. |
| Saudara kandung lelaki/perempuan | WR18–22, 29–31, 36/38 (hijab/ashabah ma'al ghair), aturan pelengkap. | KANDIDAT; tes Tahap 2 WR36/38 live; prioritas kakek/cucu/saudara belum lengkap. KHI 181–182 tidak cukup untuk semua kombinasi. |
| Saudara seayah lelaki/perempuan | WR18–25, 32–35, 37–38; dua saudari WR33 **2/3 kolektif**. | KANDIDAT; tes Tahap 2 WR32 dan 3C dua saudari live; tidak menggandakan bagian. |
| Saudara seibu lelaki/perempuan | WR18–24, 27/28 bagian tunggal/kolektif dan penghalangan. | KANDIDAT; WR27 kontrol anak ada/tidak ada live; prioritas global belum final. |
| Cucu melalui anak lelaki | WR39–43, nasab ayah terverifikasi, generasi 2. | KANDIDAT; negatif link/generasi/verifikasi ayah live 3C. Ahli waris pengganti tidak dianggap otomatis. |
| Cucu melalui anak perempuan | `CucuDariAnakPerempuan`; pilihan eksplisit KHI 185 dan ibu penghubung meninggal → WR52 `KasusPenggantiKHI185PerluReview`; ibu hidup/klasik → tidak WR52; semuanya tetap review. | **KANDIDAT/REVIEW**, positif/negatif live 3D; tidak ada bagian final atau penyamaan nasab garis putra. |
| Kakek garis ayah | WR19/24/45; ayah hidup menghalangi kakek. | KANDIDAT live 3C; kakek dengan saudara membutuhkan kebijakan. |
| Nenek garis ayah/ibu | WR23/44 tunggal; WR51A/B dua nenek bagian **1/6 kolektif kandidat**; ibu hidup memblokir. | KANDIDAT live 3C; jalur penghalang lain dan nominal antarnenek belum disahkan. |
| Paman/keponakan/kerabat jauh | Tidak ditargetkan; `ada_ahli_waris_lain` menolak final. | `OUT_OF_SCOPE`, tidak diabaikan. |

**Batas:** tidak ada klaim bahwa semua kombinasi saudara/cucu/kakek/nenek final. Detail alternatif hukum dan provenance: `LEGAL_POLICY_DECISIONS_TAHAP3D.md`.
