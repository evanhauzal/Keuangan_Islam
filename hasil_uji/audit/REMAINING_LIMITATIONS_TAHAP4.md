# Remaining limitations HIKMAH warisan Tahap 4

**Tanggal audit: 3 Desember 2026. Dokumen ini bukan fatwa atau pengesahan hukum.** Tahap 4 memperbaiki asal keputusan dan auditabilitas engine, tetapi tidak membuat KB lengkap untuk seluruh faraid.

## 1. Kasus yang tetap review tanpa nominal

| Area | Status dan alasan |
|---|---|
| **F01 — ibu+ayah** | `NEEDS_EXPERT_REVIEW`. Pilihan ayah sebagai residu 2/3 versus penerapan Pasal 177/193 belum mempunyai kebijakan final yang disahkan. |
| **F04 — ayah+putri** | `NEEDS_EXPERT_REVIEW`. Hubungan bagian dasar ayah dan sisa belum final untuk interpretasi KHI yang dipilih. |
| **F05 — istri+putri** | `NEEDS_EXPERT_REVIEW`. KHI 193 tidak secara eksplisit menyelesaikan apakah pasangan ikut radd; KB tidak memilih salah satu tafsir. |
| Saudara kandung/seayah | Baru final untuk komposisi individual tertutup dengan **sekurangnya satu laki-laki dan satu perempuan** pada satu garis, berbobot 2:1. Saudara tunggal, hanya laki-laki, hanya perempuan, ma'al-ghair, kombinasi kandung+seayah, atau keberadaan penghalang lain tetap kandidat/review kecuali pola lama Tahap 3E yang sangat terbatas. |
| Saudara seibu | Hanya pola final Tahap 3E yang terdokumentasi. Komposisi lain tetap kandidat/review. |
| Cucu garis putra/putri dan ahli waris pengganti | Klasifikasi kandidat tersedia, tetapi prioritas antargenerasi dan kebijakan Pasal 185/fikih klasik belum menjadi hak final umum. |
| Kakek dan nenek | Tidak digeneralisasi. Final nenek hanya berlaku pada pola Tahap 3E; kakek dan kombinasi lain tetap kandidat/review. |
| Paman, keponakan, dan kerabat jauh | Belum dimodelkan; harus memakai `ada_ahli_waris_lain=true` dan menghasilkan `OUT_OF_SCOPE`. |

Dasar perbedaan kebijakan F01/F04/F05 tetap dicatat di `hasil_uji/audit/LEGAL_POLICY_DECISIONS_TAHAP3D.md`; keberadaan class kandidat atau marker review bukan hak final.

## 2. Batas format input dan premis tertutup

- Format agregat tidak membawa identitas dan jenis kelamin saudara seayah/seibu, serta tidak cukup aman untuk beberapa komposisi saudara kandung. Perlu input individual agar keputusan per-ID dapat diverifikasi.
- Finalisasi bergantung pada fakta negatif eksplisit: silsilah lengkap, jumlah kerabat nol, status ayah/ibu/kakek, kelayakan nenek, harta bersama, wasiat, sengketa, dan kerabat lain. Open World Assumption tidak boleh ditafsirkan sebagai “tidak ada”.
- `rosterKandidatSinkron` adalah marker rekonsiliasi fakta yang dibangun Python dari daftar individual dan count eksplisit. Marker itu bukan kesimpulan hak; jika daftar/count tidak cocok, finalisasi ditolak.
- Input individual dengan kebijakan `KHI_PASAL185_REVIEW` atau `SUNNI_KLASIK_REVIEW` tidak masuk jalur keputusan final umum. Flag tersebut hanya menyimpan pilihan track review.
- Sistem tidak dapat mengetahui kerabat yang sama sekali tidak dilaporkan. Mitigasi tetap membutuhkan pernyataan pengguna, verifikasi dokumen, dan pemeriksaan ahli.

## 3. Sisa kode Python yang bukan sumber keputusan hukum

Audit statis masih menemukan nama hubungan pada `engine/warisan.py`, tetapi penggunaannya dibatasi pada:

1. validasi skema, gender, ID, garis keturunan, dan konsistensi count;
2. pembentukan fakta RDF dari input;
3. gate keselamatan/cakupan dan status review;
4. pencocokan anggota roster terhadap `role` yang **diberikan KB**;
5. aritmetika generik `Fraction`, aul proporsional, radd proporsional, residu berbobot, dan pembulatan rupiah.

Risiko residual yang perlu diawasi:

- `validate_scope` masih mempunyai gate profil agregat berbasis komposisi. Gate ini hanya dapat menolak/mengarahkan ke input individual, tetapi perlu dijaga agar tidak berkembang kembali menjadi pemilih hak.
- `RELATION_CLASSES`, `CORE_REQUIRED`, mapping count, dan daftar relasi yang dapat disinkronkan masih hardcoded sebagai kontrak data. Penambahan jenis kerabat harus memperbarui kontrak ini dan ontologi secara serempak.
- Status awal jalur individual memakai cabang keselamatan untuk `INCOMPLETE_DATA`, `OUT_OF_SCOPE`, `TERHALANG`, atau review sebelum proyeksi final. Cabang tersebut tidak boleh diberi fraksi/nominal.
- Adapter kompatibilitas `knowledge_fraction` dan `distribute_residue` masih ada untuk tes/pemanggil lama. Keduanya membaca metadata KB dan tidak dipakai untuk pemilihan legal produksi, tetapi sebaiknya dihapus setelah seluruh pemanggil lama dimigrasikan.
- Interpreter hanya mengenal delapan `DECISION_KINDS`. Mekanisme hukum baru harus ditambah sebagai vocabulary KB serta operasi generik yang diaudit; jangan menambahkan cabang relasi ad hoc.

## 4. Batas reasoning dan validasi formal

- ROBOT membuktikan ontologi aktif berada dalam profil **OWL 2 DL**, bukan bahwa seluruh kesimpulan hukum benar atau lengkap.
- Pemeriksaan HermiT mencatat `EXCLUDED_SWRL=99`, `OWL_ONLY_CONSISTENT=true`, dan nol named unsatisfiable classes. Karena SWRL dikeluarkan, hasil itu **tidak membuktikan konsistensi gabungan OWL+SWRL**.
- Jena Generic Rules menjalankan hasil translasi SWRL yang didukung proyek; ia bukan reasoner OWL 2 DL lengkap. Kesetaraan semantik penuh dengan semua implementasi SWRL tidak diklaim.
- Satu uji `SroiqDlInference` dilewati karena library OWLAPI/HermiT dari Protégé lokal tidak tersedia. Ini dicatat sebagai `SKIP`, bukan `PASS`.
- Perubahan ontologi atau `jena/reasoning.rules` memerlukan recreate/reload Fuseki. Menjalankan tes terhadap dataset lama dapat menghasilkan false failure atau, lebih berbahaya, bukti yang tidak sesuai artefak sumber.

## 5. Batas sumber dan validasi hukum

- Metadata mencatat KHI dan sumber Sunnah yang digunakan, tetapi sitasi dan rule belum ditinjau atau disahkan sebagai fatwa/putusan untuk kasus pengguna.
- KHI Pasal 176–182 dan 192–193 tidak menghilangkan seluruh perbedaan interpretasi prioritas, residu, dan radd. F01/F04/F05 sengaja menunjukkan gap tersebut.
- Trace `decisions` meningkatkan auditabilitas, tetapi tidak menggantikan penetapan ahli, pemeriksaan keabsahan perkawinan/keturunan, status agama, sebab/penghalang waris, harta bersama, wasiat, hibah, utang, atau putusan pengadilan.

## 6. Kriteria aman untuk perluasan berikutnya

Sebuah pola baru hanya boleh menjadi `SUCCESS` jika:

1. kebijakan hukumnya disahkan dan mempunyai sumber yang spesifik;
2. seluruh penerima, penghalang, prioritas, pool residu, fraksi/bobot, serta aul/radd dinyatakan sebagai keputusan `FINAL` di KB;
3. premis closed-world dan roster per-ID cukup untuk mencegah inferensi akibat fakta yang hilang;
4. tersedia uji live positif, negative-premise, konflik metadata, isolasi UUID, cleanup, nominal/pembulatan, API, dan regresi;
5. translator 100%, OWL 2 DL profile, serta pemeriksaan konsistensi yang jujur dijalankan ulang;
6. kasus di luar pola tetap fail-closed tanpa `pembagian` atau nominal.

Rujukan hasil aktual: `TEST_REPORT_HIKMAH_TAHAP4.md`, `hasil_uji/audit/TAHAP4_TRANSLATOR_LOG.txt`, `hasil_uji/audit/TAHAP4_REASONING_LOG.txt`, `hasil_uji/audit/TAHAP4_FINAL_SUITE.txt`, `hasil_uji/audit/TAHAP4_FULL_PROFILE.txt`, dan `hasil_uji/audit/TAHAP4_OWL_ONLY_CHECK.txt`.
