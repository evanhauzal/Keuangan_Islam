# Matriks skenario dan kontrol Tahap 3C

| Kasus dan expected | Inferensi SPARQL live / negatif | Kesimpulan dan bukti |
|---|---|---|
| F02: suami/ibu/ayah 60/20/40 jt; F03: istri/ibu/ayah 30/30/60 jt | WR49A/B hanya saat WR16 dan WR12 tersedia; jumlah istri satu eksplisit; tes menghilangkan marker → review. | `SUCCESS` agregat dan nominal per ID `p0/p1/p2`; `tests.test_tahap3c.LiveKhi3C.test_umariyatain_khi_with_husband_and_wife`, `test_missing_policy_inference_and_conflicting_counts`. |
| F06: dua putri 60/60 jt; F08: ibu/putri 30/90 jt | WR50 membutuhkan WR15, `jumlahIstri=0`, `jumlahSuami=0`; WR15 penerima harus cocok persis. Test menghapus satu penerima → `INSUFFICIENT_KNOWLEDGE`. | `SUCCESS/radd`, nominal ID dan total 120; `tests.test_warisan.IntegrationLanjutan.test_missing_radd_recipient_rejected`. |
| F05 istri/putri dan F04 ayah/putri, F01 ayah/ibu | F05 hanya WR15 tanpa WR50; F04 WR06/09/12; F01 WR11/12, tanpa kebijakan ayah. | `NEEDS_EXPERT_REVIEW`, tanpa `pembagian`; gagal terhadap expected historis. |
| Cucu putra melalui ayah tercatat, generasi 2 | WR39 kandidat; hapus edge `melaluiAnakTercatat`, ubah generasi ke 3, atau hapus verifikasi ayah → **tidak** WR39. | KANDIDAT tanpa nominal: `test_wr39_requires_father_lineage_and_generation`. |
| Dua nenek, ibu tidak hidup vs ibu hidup | WR51A/B untuk dua nenek; ibu hidup memblokir; WR44 tetap khusus satu nenek. | KANDIDAT kolektif tanpa nominal: `test_two_grandmothers_collective_candidate_not_double_final`. |
| Kakek + putra, ayah tidak hidup vs ayah hidup; dua saudari seayah | WR45 kandidat kakek hanya bila ayah absen eksplisit; WR33 kandidat dua saudari kolektif. | KANDIDAT tanpa nominal: `test_grandfather_and_collective_sisters_are_not_entitlements`. |
| F07 suami/ayah/ibu/dua putri | WR14 `AulLayak` dengan bagian tetap 5/4; rasio dinormalisasi, dua putri tidak masing-masing 2/3. | `SUCCESS/aul`, 30/20/20/80 jt dari harta bersih 150 jt pada F07; `test_F07`. |
| Dua UUID terpisah dan cleanup | ASK untuk URI sesudah penghapusan `false`; tes snapshot berubah antar tahap dan konflik `AulLayak` + `RaddLayak` gagal tertutup. | `test_advanced_case_isolation`, `test_snapshot_changed_and_cleanup`, `test_conflicting_adjustments_and_cleanup`, `audit/regression_probe_tahap3c.py`. |
| Hilang metadata pecahan / count bertentangan / kerabat luar cakupan | `INSUFFICIENT_KNOWLEDGE`/`INFERENCE_CONFLICT` atau `OUT_OF_SCOPE`. | Tidak ada nominal; lihat uji Tahap 3, Tahap 3C, `tests/test_warisan.py`. |

Setiap baris **FINAL** dibatasi pada acuan [KHI 176–180, 192–193](https://bphn.go.id/data/documents/perkawinan.pdf) serta [penjelasan hakim PA Jakarta Timur](https://pa-jakartatimur.go.id/kewarisan-ayah-dalam-perspektip-khi). Kelas kandidat bukan bagian final; kasus nenek dua orang merujuk [Tirmidzi 2027](https://hadits.tazkia.ac.id/hadits/bab/3:1387) tetapi tetap menunggu prioritas penghalang.
