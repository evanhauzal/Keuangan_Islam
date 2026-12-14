# Matriks cakupan terkini Tahap 3C — bukan fatwa

Legenda: **FINAL terbatas** = nominal agregat/individual hanya bila seluruh premis dan gate terpenuhi; **KANDIDAT** = Jena menginferensi class tetapi tidak mengizinkan nominal; **REVIEW** = belum tervalidasi. Bukti live: `tests/test_tahap3c.py`, `TAHAP3C_REGRESSION_LIVE.json`, `TAHAP3C_REASONING_LOG.txt`. Rujukan KHI [176–182, 185, 192–193](https://bphn.go.id/data/documents/perkawinan.pdf) dan [PA Jakarta Timur](https://pa-jakartatimur.go.id/kewarisan-ayah-dalam-perspektip-khi).

| Kelompok/kombinasi | KB dan bukti Jena | Nominal/keputusan |
|---|---|---|
| Pasangan + putra, ayah/ibu dengan putra, putri bersama putra | WR01–08 dan metadata bagian/bobot; tes Tahap 2/3 live tetap PASS. | FINAL terbatas bila keluarga inti lengkap, tidak ada kerabat lain; matematika Fraction Python. |
| Suami+ibu+ayah atau **satu** istri+ibu+ayah, tanpa anak/saudara | WR04/WR02, WR16, WR12 dan WR49A/B beserta sumber KHI 178(2); tes F02/F03 + ID individual live. | FINAL terbatas: F02 60/20/40 jt; F03 30/30/60 jt. |
| Ayah+ibu tanpa pasangan/anak | WR11/12 terinferensi; belum ada marker kebijakan untuk kombinasi Pasal 177. | REVIEW (F01 FAIL). |
| Ayah+putri tanpa putra | WR06/09/12 terinferensi tetapi prioritas residu belum disahkan. | REVIEW (F04 FAIL), kecuali aul teruji F07 karena total bagian awal > 1. |
| Putri tunggal/dua putri tanpa pasangan/ayah/putra; ibu+putri | WR09/10, WR17, WR15, WR50; kontrol positif/negatif dan recipient-set. | FINAL terbatas radd tanpa pasangan: F06 putri 60/60 jt; F08 ibu 30 jt dan putri 90 jt. |
| Istri+putri, radd dengan pasangan | WR01/09/17/15 tanpa WR50. | REVIEW (F05 dan API); jangan pakai aturan radd klasik sebagai default KHI. |
| Cucu melalui putra, generasi kedua | WR39–43 kini mensyaratkan `melaluiAnakTercatat`, ayah `AnakLakiLakiPewaris` terverifikasi, `generasiKeturunan=2`; uji 3 kontrol negatif live. | KANDIDAT saja; beda generasi/ayah tidak tercatat tidak final. |
| Cucu melalui putri, pengganti KHI Pasal 185 | Tidak ada aturan final untuk jalur perempuan, opsi `ahli_waris_pengganti_khi` kandidat dan pemisahan kebijakan. | REVIEW, jangan campur dengan nasab klasik cucu melalui putra. |
| Kakek dari ayah bersama putra/ayah/saudara | WR19/45 dan hijab ayah; uji positif/negatif kakek dengan putra/ayah live. | KANDIDAT; kakek bersama saudara perlu pendapat ahli. |
| Satu nenek / dua nenek dari ibu dan ayah | WR23/24/44 untuk tunggal; WR51A/B untuk **1/6 kolektif kandidat** bila kedua nenek layak terverifikasi, ibu tidak hidup; negatif ibu hidup. | KANDIDAT, **tidak** memberi tiap nenek 1/6 dan tidak final tanpa pemeriksaan semua penghalang. Rujukan [Sunan Tirmidzi 2027](https://hadits.tazkia.ac.id/hadits/bab/3:1387). |
| Saudara kandung, seayah, seibu (tunggal/kolektif/ashabah/hijab) | WR18–38 / tes Tahap 2 + Tahap 3C live kandidat seayah 2/3 **kolektif**; tanpa validasi prioritas penuh, hubungan kakek/cucu dan status kasus lain. | KANDIDAT; tidak mengalokasikan 2/3 ke setiap saudari. |
| Aul / konflik inferensi / luar cakupan | WR14 untuk total > 1; tes F07, konflik simultan aul/radd dan metadata hilang, UUID cleanup. | F07 FINAL terbatas; konflik/lengkap kurang REVIEW atau `INFERENCE_CONFLICT`; kerabat luar cakupan `OUT_OF_SCOPE`. |

**Perubahan dari matriks historis:** 75 → 80 SWRL, radd/umariyatain tertentu dipulihkan, WR39–43 bukan hanya count; keenam FAIL final tetap terlihat. Tidak mengklaim dukungan final WR18–48 secara umum.
