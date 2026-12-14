# Matriks kasus Tahap 3 — bukan fatwa

`PASS unit` berarti validasi/aritmetika lokal saja; **bukan** bukti inferensi Jena. KHI Buku II Pasal 171–185, 192–193: [rujukan BPHN](https://literasihukum.bphn.go.id/konsultasi-hukum/24272). Kebijakan KHI Pasal 185 untuk ahli waris pengganti [rujukan BPHN](https://literasihukum.bphn.go.id/konsultasi-hukum/3127). Ketentuan fikih di luar rincian KHI **belum disahkan pakar**. Fuseki Tahap 3 kemudian berhasil direstart; bukti live terbatas pada kasus yang dinyatakan PASS di bawah.

| Kasus (premis/kontrol negatif) | Class/SWRL | Jena Tahap 3 | Keputusan final / Python | Uji aktual dan status |
|---|---|---|---|---|
| Istri + putra dengan silsilah lengkap; kontra: metadata hilang/berbeda / jumlah istri salah / fakta hilang | WR01/07; metadata KHI 176–180 | **PASS live** SPARQL positif-negatif, agregat dan jalur ID individual, dua UUID terisolasi, cleanup | Agregat 140 → istri 17, putra 123; individual 120 → `w1` 15, `s1` 105. Kasus lain belum lengkap | `tests.test_tahap3.LiveTahap3` 3/3 PASS; **PARTIALLY_SUPPORTED** |
| Putri tanpa putra, ibu, ayah; kontra: tanpa penetapan radd | WR05–06,09–10,12,14–15 | Uji regresi lama aul PASS live, radd aman ditahan | Aul tetap aritmetika bila inferensi dan cakupan lengkap; radd sekarang `NEEDS_EXPERT_REVIEW` | 10 expected lama terkait gate gagal; **PARTIALLY_SUPPORTED** |
| Ayah + ibu tanpa keturunan; kontra: konflik kebijakan KHI | WR11–12 | inferensi lama live, final ditahan | `NEEDS_EXPERT_REVIEW`, tidak ada nominal | guard ada; **NEEDS_EXPERT_REVIEW** |
| Umariyatain pasangan + ayah + ibu; kontra: WR16 inferensi tidak ada | WR16A/B | inferensi lama live, final ditahan | `NEEDS_EXPERT_REVIEW` bahkan jika WR16 kandidat terinferensi | guard unit dan suite live; **NEEDS_EXPERT_REVIEW** |
| Saudara kandung, seayah, seibu (tunggal/kolektif/ma'al ghair); kontra: ayah/anak/cucu penghalang | WR18–38, 27–31 guards nol integer | WR27/32/36–38 diulang PASS live via `FusekiTahap2` | Individual kandidat/terhalang, **tidak ada bagian final** | live parsial; **NEEDS_EXPERT_REVIEW** |
| Cucu garis putra generasi 2, ayahnya tercatat wafat; kontra: ID ayah tidak ada/tidak terverifikasi atau generasi 3 | WR39–43; `melaluiAnakTercatat` belum dipakai oleh WR39–43 | Belum diuji WR39–43 live | Nasab diverifikasi sebagai input; bagian/hijab belum final | positif/negatif input PASS unit; **NEEDS_EXPERT_REVIEW** |
| Kakek tanpa ayah, bersama anak dan/atau saudara; kontra: ayah hidup | WR19/24/45 | WR45 live belum | Klasifikasi kandidat, **tidak ada nominal**; kebijakan kakek-saudara belum dipilih | statis saja; **NEEDS_EXPERT_REVIEW** |
| Nenek dari ayah/ibu (1 atau 2); kontra: ibu hidup | WR23/44 | WR44 positif-negatif diulang live; dua nenek belum | 1/6 kolektif dan prioritas belum final; tanpa nominal | live WR44; **NEEDS_EXPERT_REVIEW** |
| Pengganti KHI, sengketa, harta bersama, wasiat; kontra: fakta belum lengkap | WR26,46–48 | Historis penanda | `NEEDS_EXPERT_REVIEW`, tak ada nominal | Tahap 2 marker test; **NEEDS_EXPERT_REVIEW** |
| Di luar cakupan (paman, keponakan, kerabat jauh) atau fakta keluarga tidak lengkap | Tidak ada rule final | Tidak perlu | `OUT_OF_SCOPE`/`INCOMPLETE_DATA`, CSP tidak berjalan | PASS unit/API mock; **PARTIALLY_SUPPORTED** |

Tidak ada klaim semua kombinasi ahli waris diuji atau semua sumber fikih divalidasi. Kelas kandidat WR18–48 tidak boleh diubah menjadi final hanya karena nama kelas mengandung `Bagian`.
