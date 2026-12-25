# Catatan perbaikan pembagian warisan — rancangan dan progres terbatas

**Tujuan:** kasus yang *seluruh* hak dan penghalangnya telah diputuskan serta divalidasi oleh basis pengetahuan (KB) dapat menghasilkan nominal per orang; kerabat yang terhalang tetap tercatat dengan alasan dan bagian **Rp0**. `KANDIDAT` atau pecahan awal saja **tidak** boleh otomatis diubah menjadi hak final. Dokumen ini bukan fatwa atau persetujuan ahli atas penafsiran hukum baru.

## Temuan dari percobaan pengguna

| Komposisi | Hasil sekarang | Yang perlu diperbaiki |
|---|---|---|
| Istri + putra + putri + cucu garis putra yang hidup dan terhalang | Cucu memperoleh `TerhalangOlehAnakLakiLaki`, tetapi pembagian dapat tetap `NEEDS_EXPERT_REVIEW`. | Hubungkan bukti hijab yang sah dengan keputusan final `BLOCKED` **untuk ID cucu**, dan pastikan setiap penerima lainnya memiliki keputusan final. Cucu tetap ada dalam input dan dilaporkan sebagai terhalang/Rp0. |
| Putra + saudara yang terhalang | WR18 juga dapat menandai saudara terhalang, tetapi penanda klasifikasi belum otomatis mencakup ID-nya pada verifikasi pembagian. | Audit kondisi hijab per jenis saudara, sumber hukum, prioritas, dan keputusan `BLOCKED`; jangan menganggap semua kerabat bernama saudara selalu terhalang. |
| Ayah + ibu saja (F01), tanpa pasangan/anak/kerabat lain | Pada input individual lengkap kini menggunakan kebijakan aplikasi KHI Pasal 177, 178(1), 193: bagian awal 1/3 tiap orang, sisa diradd berimbang, hasil 1/2 ayah + 1/2 ibu. | Verifikasi seluruh kategori kerabat dan kewajiban; kasus dengan fakta tidak lengkap tetap review. Format agregat lama bukan bagian perluasan ini. |
| Istri + putri + saudara kandung laki-laki dan perempuan | Ada klasifikasi kerabat, tetapi WR59 final saudara mensyaratkan *tidak ada* anak **dan** pasangan; komposisi ini tidak dicakup. | Tinjau prioritas dan residu kombinasi tersebut secara terpisah; tidak cukup menghapus premis WR59. |
| Ayah + putri (F04), atau istri + putri (F05) pada KHI | Kesimpulan bagian awal ada, keputusan residu/radd KHI belum final pada profil tersebut. | Validasi kebijakan per komposisi. `SUNNI_JUMHUR_RADD` sudah final **hanya** untuk susunan terbatas yang terbukti; jangan memakainya diam-diam untuk KHI. |

**Yang sudah bekerja:** beberapa kasus keluarga inti, umariyatain KHI, radd KHI tanpa pasangan, dan beberapa susunan saudara tanpa anak/pasangan mempunyai hasil final teruji. Jangan mengubah perilaku tersebut saat memperluas cakupan.

### Inventaris awal semua hubungan yang dapat diinput

`engine/warisan.py:RELATION_CLASSES` mengizinkan **20 jenis hubungan**. Pemeriksaan metadata `statusKeputusan = FINAL` dan `peranKeluargaFinal` pada OWL aktif menunjukkan:

| Hubungan | Keadaan KB aktif |
|---|---|
| Istri, suami, anak laki-laki, anak perempuan, ayah, ibu | Memiliki sejumlah kelas keputusan final **pada premis tertentu**, bukan untuk semua komposisi. F01 individual tertutup kini final menurut kebijakan aplikasi; F04/F05 tetap bisa review. |
| Saudara kandung laki-laki/perempuan; saudara seayah laki-laki/perempuan; saudara seibu laki-laki/perempuan | Keputusan WR63 kini menuntaskan **saudara saja dalam satu garis**: kandung/seayah hanya laki-laki, hanya perempuan, atau seibu campuran jenis kelamin. Kandung/seayah campuran laki/perempuan telah didukung WR59/60. Kombinasi silang garis atau bersama ahli waris lain belum otomatis final. |
| Nenek dari ibu/ayah | Memiliki keputusan final kolektif 3E **untuk susunan terverifikasi tertentu**; kandidat nenek lain belum otomatis final. |
| Cucu laki-laki/perempuan garis putra | WR64 kini final **hanya untuk satu cucu garis putra sebagai satu-satunya ahli waris hidup**, dengan ayah penghubung terverifikasi yang tercatat dan wafat sebelum pewaris. Dua cucu atau orang tua yang masih hidup tidak termasuk. |
| Cucu laki-laki/perempuan garis putri; kakek dari ayah; ahli waris pengganti KHI | **Belum memiliki keputusan final beranotasi peran yang mencakup semua kasus** di OWL aktif. Ada klasifikasi/kandidat/penanda review, tetapi nominal untuk susunan ini tidak dapat diaktifkan dengan status kandidat saja. |

Inventaris ini adalah metadata **per peran**, bukan bukti bahwa setiap keputusan tersebut akan terinferensi untuk input apa pun. Keputusan `BLOCKED` final per-ID juga perlu diaudit terpisah dari metadata hak penerima.

## Mengapa tidak cukup mengubah status `KANDIDAT` menjadi `SUCCESS`

- WR18 telah menyimpulkan hijab individu, tetapi kelas `TerhalangOlehAnakLakiLaki` belum merupakan keputusan `BLOCKED` final dengan metadata/sumber yang dapat dibaca jalur keputusan individu.
- `engine/warisan.py` kini menghitung `covered_ids` dan ID `BLOCKED` final secara terpisah, tetapi ontologi aktif belum memberikan keputusan hijab final per-ID untuk seluruh kasus. Lihat `adjudicate_kb_decisions()` dan `resolve_final_individual_decisions()`.
- `engine/jena_service.py:get_relative_decisions()` hanya membaca keputusan yang melekat pada kelas hasil inferensi serta metadata keputusan finalnya. Penanda klasifikasi saja tidak cukup.
- F04/F05 dan kombinasi istri+putri+saudara masih memiliki persoalan **kebijakan/cakupan hukum**, bukan sekadar kondisi Python yang menolak keluaran. Untuk F01, pemilik produk memilih pembacaan KHI 1/2–1/2 yang dijelaskan hakim PA Jakarta Timur; pilihan ini tidak berlaku pada komposisi lain dan bukan putusan pengadilan atas perkara nyata.

## Tahapan usulan

1. **Inventarisasi kasus dan kebijakan.** Buat matriks per susunan keluarga: fakta positif/negatif yang harus terverifikasi, kelas hasil Jena, penerima, penghalang, sumber, profil hukum, status validasi, dan hasil yang diharapkan. Tandai keputusan `BELUM_DISAHKAN` secara eksplisit. Pisahkan `INCOMPLETE_DATA` dari `NEEDS_EXPERT_REVIEW`.
2. **Finalisasi penghalang yang memang sudah terbukti.** Dengan tinjauan hukum, definisikan keputusan `BLOCKED` final yang spesifik (atau aturan tambahan bila premis WR18 belum cukup): siapa targetnya, siapa penghalangnya, kapan berlaku, sumber, dan profilnya. Jangan memberi metadata `FINAL` menyeluruh pada kelas hijab umum tanpa mengecek semua konteks. Baca keputusan per-ID dari Jena; ubah pemeriksaan Python sehingga ID yang terbukti `BLOCKED` dianggap **tercakup**, tetapi **tidak** ditambahkan sebagai penerima sisa/bagian. Tampilkan ID, hubungan, alasan/aturan hijab, dan `nominal: 0` pada daftar terhalang; total distribusi tetap sama dengan harta bersih.
3. **Perluas keputusan penerima secara bertahap.** F01 individual telah diputuskan pemilik produk menurut pembacaan KHI 1/2–1/2 dan disimpan sebagai premis tertutup, metadata keputusan, serta uji positif-negatif di OWL/SWRL → Jena. Lanjutkan F04, F05 KHI, dan istri+putri+saudara hanya setelah keputusan masing-masing ditetapkan. Bila ada dua tafsir yang berlainan, pisahkan profil dan tampilkan asal kebijakannya; jangan menggabungkan pecahan dari profil berbeda.
4. **Perbaiki pengalaman pengguna.** Gunakan kebijakan utama yang dinyatakan jelas, bukan pergantian profil diam-diam agar nominal muncul. Untuk hasil review tampilkan alasan spesifik (misalnya `PENGHALANG_BELUM_FINAL`, `RESIDU_BELUM_FINAL`, `KEBIJAKAN_BELUM_TERVALIDASI`, atau `FAKTA_BELUM_LENGKAP`) dan kerabat/keputusan yang belum terbukti, tanpa mengekspos detail teknis sebagai nasihat hukum. Keluarkan `SUCCESS` dan rupiah hanya bila semua keputusan final konsisten.
5. **Regresi dan bukti.** Uji kasus dengan cucu terhalang, saudara terhalang, dan kasus tanpa penghalang; uji penolakan bila penghalang tidak hadir/meninggal, silsilah tidak terverifikasi, fakta jumlah bertentangan, kebijakan berbeda, atau kerabat lain belum diputuskan. Uji penjumlahan seluruh nominal termasuk Rp0 terhalang, pembulatan, isolasi dan pembersihan UUID, serta tampilan UI. Catat hasil uji nyata, bukan sekadar kecocokan berkas aturan.

## Kriteria selesai per kasus

- Ada keputusan final KB/Jena yang **tertelusur per ID atau kelompok**, sesuai fakta dan satu profil yang dinyatakan; tidak ada bagian dibuat berdasarkan jenis hubungan di Python semata.
- Setiap orang yang tercatat dan layak diperiksa tercakup sebagai **penerima final** atau **terhalang final** dengan alasan; nama terhalang tetap terlihat dan nominalnya Rp0.
- Bagian seluruh penerima tepat menghabiskan harta bersih; tidak ada alokasi ganda, keputusan kebijakan silang, atau nominal saat fakta/bukti kurang.
- Pengujian positif dan negatif berjalan pada layanan Jena yang memakai ontologi dan aturan terbaru; laporan mencatat cakupan dan batas yang masih terbuka.

**Keputusan yang masih harus didapat sebelum menulis nominal lain:** persetujuan ahli/pemilik kebijakan untuk F04/F05 dan komposisi istri+putri+saudara, serta verifikasi bahwa syarat hijab yang akan ditingkatkan menjadi `BLOCKED` final mencukupi dalam setiap kasus yang dituju. Sampai itu ada, pertahankan `NEEDS_EXPERT_REVIEW` untuk kasus yang belum terbukti.

**Konfirmasi pengguna (15 Desember 2026):** dokumen/keputusan ahli tertulis untuk kasus lain yang belum final **belum tersedia**. Untuk F01 saja, pengguna memilih kebijakan aplikasi 1/2–1/2 sesuai penjelasan KHI dari hakim PA Jakarta Timur. Ini bukan pengesahan ahli atas semua kasus, tidak mengesahkan WR18 sebagai hak nol secara otomatis, dan tidak menghasilkan nominal untuk susunan di luar premis tertutup.

## Progres eksekusi (15 Desember 2026)

- `engine/warisan.py`: keputusan `BLOCKED` final **per ID** yang benar-benar berasal dari metadata KB kini dapat memenuhi cakupan seluruh anggota keluarga tanpa menerima bagian. Diperiksa kecocokan peran, ID, dan konflik hak ganda; keputusan hijab agregat tanpa identitas per orang **tidak** diangkat menjadi bukti individual. Pesan review menyebut ID yang masih belum memiliki keputusan final.
- `frontend/warisan-individual.js`: jika ada keputusan terhalang final, tampilkan ID, kelompok, alasan, dan Rp0 terpisah dari daftar penerima. Mode pemeriksaan ahli menjelaskan bahwa nominal tidak tersedia pada profil itu.
- `tests/test_warisan_final_blocked.py` menguji kontrak interpreter untuk beberapa peran, bukti metadata, ketidaklengkapan, dan konflik. `tests/test_f01_khi.py` membuktikan F01 lengkap menghasilkan nominal per-ID pada Jena dan API, sementara `tests/test_warisan_review_boundaries.py` menguji F01 dengan fakta nenek belum terverifikasi, campuran istri+putri+saudara, dan cucu terhalang tetap review.
- **Sudah dilakukan untuk F01 individual saja:** WR62A–D dalam OWL dan aturan Jena memilih kasus ayah+ibu tertutup, menetapkan bagian awal ayah 1/3 serta ibu 1/3 (WR11), kemudian radd KHI 193 yang menghasilkan 1/2 per ID. Dropdown akademik tetap dihapus; tidak ada keputusan dibuat di Python dari status `KANDIDAT`. `scripts/add_f01_khi_policy.py` menyimpan migrasi idempoten.
- **Perluasan berikutnya:** WR63 menyelesaikan susunan saudara saja di atas berdasarkan KHI Pasal 181/182 dan penyelesaian radd Pasal 193; WR64 menyelesaikan satu cucu garis putra dari anak laki-laki penghubung yang telah wafat menurut kebijakan aplikasi KHI Pasal 185. Perpindahan hak dicatat di OWL/Jena dan dihitung per ID; orang tua penghubung yang wafat tetap tercatat, bukan penerima nominal. Migrasi: `scripts/add_siblings_only_khi_policy.py` dan `scripts/add_only_grandchild_khi_policy.py`.
- **Belum dilakukan:** mengesahkan keputusan hijab `BLOCKED` final pada OWL atau membuka nominal untuk **semua** kombinasi saudara/cucu/kakek/nenek, F04/F05, banyak cabang cucu pengganti, serta cucu garis putri. Tidak adanya penanda penghalang bukan bukti otomatis seluruh kandidat menerima; distribusi hanya dibuka untuk premis yang sudah ditetapkan.

**Perubahan atas permintaan pengguna:** dropdown simulasi akademik dihapus dari API, frontend, tes, dan berkas implementasi. Kasus ayah+ibu pada dropdown KHI sekarang memperoleh nominal **hanya bila** semua fakta keluarga dan cakupannya terverifikasi. Kerabat berstatus `KANDIDAT` dalam kasus lain tidak otomatis berhak menerima bagian; mengubah semuanya menjadi rupiah tanpa penyelesaian hijab dan residu yang disahkan dapat menghasilkan pembagian yang salah. Kasus belum didukung tetap `NEEDS_EXPERT_REVIEW` dan tidak mengaktifkan CSP.

**Rujukan implementasi:** `engine/warisan.py` (`build_individual_facts`, `parse_kb_decisions`, `adjudicate_kb_decisions`, `resolve_final_individual_decisions`), `engine/jena_service.py` (`get_relative_decisions`), `jena/reasoning.rules` (WR18, WR59, WR61), `tests/test_tahap3c.py`, `tests/test_tahap3d.py`, `tests/test_tahap4.py`, `tests/test_tahap5c.py`, dan `hasil_uji/audit/LEGAL_POLICY_DECISIONS_TAHAP3D.md`.
# Kompatibilitas Protégé 5.2 / SWRLTab

Log Protégé menunjukkan ontologi dapat dimuat, tetapi SWRLTab gagal mengompilasi
`WR64B_HakFinalCucuPerempuanPenggantiTunggalKHI`: OWLAPI 4.2.8 membacanya dengan
*body* kosong walau RDFLib/Jena membacanya utuh. Empat aturan WR64B/WR65 telah
diserialisasi sebagai daftar atom anonim bertingkat (`scripts/repair_protege_swrl.py`);
aturan dan keputusan hukumnya **tidak dihapus**. Pengujian dengan JAR yang sama
seperti Protégé 5.2 sekarang dapat membuat engine SWRLTab, tetap memuat 146 aturan;
penerjemah Jena juga tetap menghasilkan 146 aturan. Tutup lalu buka ulang OWL ini
di Protégé agar tab memuat versi terbaru dari disk.
