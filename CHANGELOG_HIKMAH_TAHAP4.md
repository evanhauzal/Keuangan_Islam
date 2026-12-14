# Changelog HIKMAH warisan Tahap 4 — 3 Desember 2026

## Keputusan hukum dipindahkan ke kontrak KB

- Menambahkan kosakata keputusan terstandar pada `HIKMAH_SROIQD_Warisan_Tahap2.owl`: `jenisKeputusanHukum`, `statusKeputusan`, ID kelompok/pool residu, peran, label penerima, bobot, properti jumlah penerima, dependensi kelas kasus, kode aturan, dan sumber hukum.
- Menandai keputusan yang boleh diproyeksikan sebagai `FINAL`. Python hanya memahami jenis generik `FIXED`, `REMAINDER_FRACTION`, `RESIDUE_WEIGHTED`, `RESIDUE_SINGLE`, `AUL`, `RADD`, `RADD_RECIPIENT`, dan `BLOCKED`; nama hubungan, kode WR, atau nama kelas tidak dipakai untuk memilih hak/fraksi final.
- Menstandarkan metadata keputusan lama yang sudah final, termasuk bagian tetap, umariyatain, aul/radd terbatas, hijab, hak final Tahap 3E, dan residu anak. Fraksi tetap dibaca dari metadata OWL yang diinferensikan Jena.
- Menambahkan `scripts/extend_tahap4_knowledge.py` sebagai migrasi idempoten/reproducible. Ontologi aktif setelah migrasi berisi **7.024 triples** dan **99 SWRL rules**.

## Aturan baru WR57–WR60

- **WR57A/B:** hak final residu anak laki-laki/perempuan dengan pool dan bobot KB 2:1.
- **WR58:** hak final residu ayah hanya untuk marker umariyatain KHI yang sudah tervalidasi.
- **WR59A–D:** marker kasus, kelayakan bil-ghair, dan hak final per-ID untuk campuran saudara kandung laki-laki/perempuan.
- **WR60A–D:** pola setara untuk campuran saudara seayah laki-laki/perempuan.
- WR59/WR60 mensyaratkan sekurangnya satu laki-laki dan satu perempuan, roster sinkron, silsilah lengkap, seluruh penghalang relevan nol, tidak ada pasangan/anak/cucu/kakek/nenek/seibu, serta fakta negatif eksplisit. Kasus saudara tunggal atau komposisi lain tidak digeneralisasi menjadi `SUCCESS`.

## Refaktor engine dan Jena

- `engine/warisan.py` sekarang mem-parsing metadata keputusan `FINAL`, menolak metadata hilang/berkonflik, memeriksa cakupan semua kerabat aktif, lalu menjalankan aritmetika generik. Pemilihan penerima, prioritas residu, fraksi, hijab, aul/radd, dan hak final berasal dari keputusan KB/Jena.
- Menghapus proyektor legal rekursif `resolve_verified_core_family` dan cabang produksi Python yang sebelumnya memilih bagian berdasarkan komposisi keluarga.
- Tahap kedua hanya mengirim total bagian awal hasil aritmetika ke Jena; kelayakan aul/radd dan penerimanya harus kembali sebagai keputusan KB sebelum nominal dihitung.
- Menambahkan trace respons `decisions`/`keputusan_final_kb` berisi kelas keputusan, eligibility, tipe bagian, kelompok/pool, aturan sumber, sumber hukum, status final, fraksi/bobot, dan ID relatif bila ada.
- Mempertahankan `knowledge_fraction` dan `distribute_residue` sebagai adapter kompatibilitas yang membaca metadata KB; keduanya tidak memilih keputusan hukum pada jalur produksi.
- `engine/jena_service.py` memperluas SPARQL untuk mengambil metadata keputusan kasus dan per-ID yang dibatasi UUID. Query tidak memakai `BIND`/`IF` untuk menciptakan keputusan legal.
- Menambahkan validasi snapshot dua tahap, konflik metadata, coverage roster, sumber wajib, dependency class, pool residu tunggal, rekonsiliasi nominal, dan cleanup seluruh resource milik UUID kasus.

## Translator dan pengujian

- `scripts/swrl_to_jena.py` kini menerima `--source`/`--output`, memvalidasi deklarasi class/property dan tipe atom, menolak built-in pada head, mengumpulkan kegagalan terstruktur, serta hanya menulis output setelah seluruh aturan valid.
- `jena/reasoning.rules` diregenerasi: **99/99** aturan berhasil diterjemahkan, 0 gagal.
- Menambahkan `tests/test_tahap4.py`: kontrak ontologi, aritmetika berbobot, fail-closed jika KB tidak lengkap, dua kasus saudara live, premis negatif, provenance, dan cleanup.
- Memperbarui inventaris `tests/test_tahap2.py` dari 88 menjadi **99** aturan yang memang ada setelah penambahan sebelas rule Tahap 4.
- Hasil akhir: reasoning live **31/31 PASS**; regresi terarah **18/18 PASS**; zakat/CSP **34/34 PASS**; suite penuh **137 = 130 PASS / 6 FAIL historis / 1 SKIP**; ROBOT OWL 2 DL PASS; OWL-only konsisten dengan 0 named unsatisfiable classes.

## Perilaku aman yang sengaja dipertahankan

- F01, F04, dan F05 tetap `NEEDS_EXPERT_REVIEW` tanpa nominal.
- Enam tes lama yang masih mengharapkan `SUCCESS` untuk kasus tersebut atau turunannya tetap gagal secara terbuka; expected lama tidak diubah untuk menyembunyikan gap kebijakan.
- Cucu, kakek/nenek, saudara tunggal, ma'al-ghair, kombinasi saudara lain, kebijakan KHI Pasal 185, dan fikih klasik tidak dipaksa final di luar pola yang telah diverifikasi.
- Tidak ada klaim konsistensi lengkap OWL+SWRL atau kelengkapan hukum seluruh faraid.
