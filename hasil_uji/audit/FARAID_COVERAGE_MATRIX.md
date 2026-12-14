# Matriks kelengkapan faraid — bukan fatwa

**Status terkini Tahap 3D (2 Desember 2026):** tabel lama di bawah merupakan baseline historis. Rujuk [cakupan Tahap 3D](FARAID_COVERAGE_MATRIX_TAHAP3D.md), [matriks kasus](FARAID_CASE_MATRIX_TAHAP3D.md), [ledger kebijakan](LEGAL_POLICY_DECISIONS_TAHAP3D.md) dan [laporan tes](../TEST_REPORT_WARISAN_TAHAP3D.md). Ontologi kini **81 SWRL**, enam FAIL hukum tetap terbuka; jangan mengutip tabel historis sebagai status final.

**Pembaruan Tahap 3C (2 Desember 2026):** tabel historis di bawah bukan status terkini. Hasil live dan enam regresi yang sengaja tetap FAIL tercatat dalam [matriks cakupan Tahap 3C](FARAID_COVERAGE_MATRIX_TAHAP3C.md), [matriks kasus Tahap 3C](FARAID_CASE_MATRIX_TAHAP3C.md), dan [laporan uji](../TEST_REPORT_WARISAN_TAHAP3C.md). OWL aktif kini memuat 80 SWRL, sehingga angka Tahap 3 di bawah tidak boleh digunakan sebagai klaim saat ini.

**Pembaruan Tahap 3 (2 Desember 2026):** tabel F01–F19 di bawah mencatat **baseline historis Tahap 2**, bukan pengujian ulang semua kombinasi. Perubahan saat ini: pecahan WR01–06/09–11/16 dan bobot WR07 berada di metadata OWL yang dibaca SPARQL; tanpa metadata yang valid tidak ada nominal. Umariyatain, ayah tanpa keturunan dan radd **ditahan `NEEDS_EXPERT_REVIEW`** (expected historis Tahap 2 untuk kasus-kasus itu tidak lagi berlaku). Cucu wajib menyebut ID ayah dan generasi 2 yang terverifikasi; OWL WR39–43 belum memakai property jalur tersebut untuk keputusan final. Fuseki telah direstart dan diuji nyata untuk kasus terbatas; bukan klaim seluruh WR18–48 final. Lihat `hasil_uji/audit/FARAID_CASE_MATRIX_TAHAP3.md`, `hasil_uji/audit/HARDCODE_AUDIT_TAHAP3.md`, dan `TEST_REPORT_WARISAN_TAHAP3.md`.

| Kelompok | Class | SWRL | Jena Tahap 3 | Final | Python | Uji Tahap 3 | Dasar hukum | Status |
|---|---|---|---|---|---|---|---|---|
| Pasangan | ada | WR01–04 | WR01 live | istri + putra: agregat dan ID individual | pecahan OWL, nominal Python | live positif-negatif | KHI 179–180 | PARTIALLY_SUPPORTED |
| Ayah/ibu | ada | WR05–06,11–12,16 | WR05–06 dan sebagian WR11–12 live; WR16 belum uji terarah | hanya bersama putra/putri dalam agregat sempit; kasus diperselisihkan ditahan | agregat | reasoning 31/31 + guard unit | KHI 177–178, rincian ayah/umariyatain perlu pakar | PARTIALLY_SUPPORTED |
| Anak laki-laki/perempuan | ada | WR07,09–10 | WR07 live | agregat bersama putra; ID individual putra live | bobot OWL, nominal Python | unit + live | KHI 176 | PARTIALLY_SUPPORTED |
| Cucu laki-laki/perempuan garis putra | ada | WR18,39–43 | belum live | tidak | tidak | validasi silsilah unit | KHI 185 dan fikih perlu kebijakan | NEEDS_EXPERT_REVIEW |
| Kakek dari ayah | ada | WR19,24,45 | belum live | tidak | tidak | statis | prioritas fikih belum disahkan | NEEDS_EXPERT_REVIEW |
| Nenek dari ayah/ibu | ada | WR23,44 | WR44 live | tidak | tidak | live positif-negatif WR44 | fikih kolektif/hijab perlu pakar | NEEDS_EXPERT_REVIEW |
| Saudara kandung, seayah, seibu L/P | ada | WR18–38 | WR27/32/36–38 live | tidak | tidak | live parsial | KHI 181–182, prioritas perlu pakar | NEEDS_EXPERT_REVIEW |
| Kerabat jauh | sebagian | tidak final | tidak | tidak | tidak | deteksi `OUT_OF_SCOPE` unit | tidak dikembangkan | NOT_IMPLEMENTED |

Istilah status mengacu **dukungan keputusan final**, bukan hanya Class/rule yang tersedia. Sumber: KHI Buku II Pasal 171–185, 192–193 (https://literasihukum.bphn.go.id/konsultasi-hukum/24272); KHI Pasal 185 (https://literasihukum.bphn.go.id/konsultasi-hukum/3127). Dasar fikih klasik untuk konfigurasi yang tidak dirinci KHI harus diverifikasi pakar; tidak diasumsikan setara KHI.

| ID | Topik | Dasar hukum | Class | SWRL | Jena | Python | Test | Status |
|---|---|---|---|---|---|---|---|---|
| F01 | Pasangan, anak, orang tua dalam kasus agregat sempit | KHI 176–180 | BagianIstri*, BagianSuami*, BagianIbu*, BagianDasarAyah* | WR01–06, WR09–12 | diterjemahkan | nominal agregat terbatas | unit + integrasi Fuseki lulus | PARTIALLY_SUPPORTED |
| F02 | Anak laki-laki dan perempuan 2:1 | KHI 176 | AnakLakiLakiAshabah | WR07 | diterjemahkan | `Fraction`, pembulatan konservatif | unit; integrasi belum | PARTIALLY_SUPPORTED |
| F03 | Saudara kandung/seayah/seibu | KHI 181–182; fikih perlu kajian | BagianSaudara*, Terhalang* | WR18–38; WR27–31 count guards diperbaiki | klasifikasi | tidak ada bagian final individual | WR27, WR32, WR36→38 live positif-negatif; variasi lain belum | NEEDS_EXPERT_REVIEW |
| F04 | Ashabah binafsihi | fikih, urutan prioritas ditinjau | *AshabahBinafsihi | WR31,35,39 | kandidat | residu anak laki-laki pada kasus sempit | unit lama saja | PARTIALLY_SUPPORTED |
| F05 | Ashabah bil ghair | KHI 176; fikih | AnakLakiLakiAshabah | WR07 | terbatas | distribusi anak 2:1 | unit lama | PARTIALLY_SUPPORTED |
| F06 | Ashabah ma'al ghair | fikih prioritas global | *AshabahMaalGhair | WR36–38 | kandidat | tidak final | statis | NEEDS_EXPERT_REVIEW |
| F07 | Hijab hirman | KHI/fikih per relasi | TerhalangOleh* | WR08,13,18–25,38,43 | klasifikasi | agregat saudara kandung tertentu | statis; live belum | PARTIALLY_SUPPORTED |
| F08 | Hijab nuqshan | KHI 176–180 | BagianIstri*, BagianIbu* | WR01–06 | terbatas | agregat sempit | unit lama | PARTIALLY_SUPPORTED |
| F09 | Cucu garis putra/generasi | fikih; status KHI perlu audit | BagianCucu*, CucuLakiLaki* | WR39–43 | kandidat | tidak final | statis | NEEDS_EXPERT_REVIEW |
| F10 | Kakek dan nenek | fikih dan prioritas | BagianNenekSeperenamKandidat, BagianKakekSeperenamKandidat | WR44–45 | kandidat | tidak final | statis; WR44 live positif/negatif, cleanup, isolasi lulus; WR45 live belum | NEEDS_EXPERT_REVIEW |
| F11 | Aul | KHI 192 | AulLayak | WR14 | kelayakan agregat | proporsional `Fraction` | unit lama; live belum | PARTIALLY_SUPPORTED |
| F12 | Radd | KHI 193; penerima/pasangan berbeda pendekatan | RaddLayak | WR15* | kelayakan agregat sempit | terbatas, bukan universal | unit lama; live belum | NEEDS_EXPERT_REVIEW |
| F13 | Umariyatain | fikih, KHI perlu kebijakan | IbuSepertigaSisa* | WR16* | agregat | kasus sempit | unit lama; live belum | NEEDS_EXPERT_REVIEW |
| F14 | Ahli waris pengganti | KHI 185 | KasusWarisMembutuhkanKebijakanPengganti | WR26,48 | penanda | **tanpa nominal** | statis | NEEDS_EXPERT_REVIEW |
| F15 | Musytarakah / akdariyah / kakek bersama saudara | mazhab berbeda | belum final | — | — | — | — | NOT_IMPLEMENTED |
| F16 | Harta bersama/wasiat | KHI 96–97, 194–209; fakta wajib | KasusWarisAdaKondisiHartaBersama, KasusWarisAdaWasiat | WR46–47 | penanda | tidak otomatis mengurangi harta | statis | NEEDS_EXPERT_REVIEW |
| F17 | Syarat hidup, nasab, penghalang waris | KHI 171–173 | AhliWaris | WR18–48 (sebagian) | premis eksplisit | ID dan status divalidasi, blocked tidak ditautkan | unit positif-negatif | PARTIALLY_SUPPORTED |
| F18 | Dzawil arham, ashabah paman/keponakan, janin | fikih; penetapan pakar | sebagian Class | — | — | — | — | NOT_IMPLEMENTED |
| F19 | Distribusi CSP setelah keputusan final | mengikuti hasil faraid | — | — | — | tidak mengubah hak; gated `SUCCESS` | unit integrasi tertunda | PARTIALLY_SUPPORTED |

## Matriks kombinasi ahli waris (bukan jumlah aturan)

| Kombinasi | Jalur | Harapan yang aman | Status uji |
|---|---|---|---|
| 1 istri + 2 putra; input agregat lengkap | lama | bagian istri + residu, hanya bila inferensi Jena lengkap | test lama; live belum |
| 1 suami + ibu + putri | lama | pemeriksaan aul/radd sesuai premis KB; tidak menebak | test lama; live belum |
| 1 nenek ibu, ibu eksplisit tidak hidup | individual | kandidat WR44, **bukan** bagian final | statis, mock, live positif/negatif PASS |
| Nenek ibu + ibu hidup | individual | kandidat WR44 tidak boleh muncul | live belum |
| 2 saudari seayah, tanpa penghalang | individual | 2/3 **kolektif** masih kandidat | live belum |
| Saudari kandung + putri + saudari seayah | individual | WR36→WR38 kandidat hijab; tinjau prioritas | live positif-negatif PASS |
| Cucu garis putra + putra hidup | individual | tidak boleh lolos prioritas otomatis | live belum |
| Saudari seibu + anak perempuan dibanding tanpa anak | individual | WR27 aktif hanya ketika count anak nol dan penghalang lain eksplisit absen; tidak otomatis nominal | live positif-negatif PASS |
| Kerabat wafat / nasab tidak terverifikasi / penghalang | individual | tidak ditautkan sebagai kandidat, tanpa nominal | unit PASS; live belum |
| Ahli waris pengganti KHI + wasiat | individual | penanda saja, `NEEDS_EXPERT_REVIEW` | unit aman; live belum |

**Kebijakan:** `KHI_REVIEW` (default individual; tidak mengotorisasi bagian final) atau `SUNNI_KLASIK_REVIEW` eksplisit. Flag `kebijakanFikihSunniKlasik=true` tanpa kebijakan eksplisit ditolak. Belum dipilih kebijakan penyelesaian radd, musytarakah, akdariyah, maupun kakek bersama saudara: tanpa keputusan pakar tidak ada nominal Tahap 2.
