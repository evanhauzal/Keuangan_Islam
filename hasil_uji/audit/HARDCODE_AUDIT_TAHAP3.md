# Audit hardcode hukum — 2 Desember 2026

| Tempat | Temuan aktual | Status |
|---|---|---|
| `FIXED` di `engine/warisan.py` | Sekarang hanya mengaitkan nama class dengan kode WR; **tidak** menyimpan pecahan. Pecahan ditarik melalui SPARQL dari class terinferensi dan diaudit `knowledge_fraction`. | PARTIALLY_SUPPORTED |
| `distribute_residue` | Bobot anak 2:1 dibaca dari metadata class WR07 di OWL; Python hanya menghitung `Fraction` dan agregasi. | PARTIALLY_SUPPORTED |
| `resolve_extended` / `resolve_inferred_shares` | Daftar expected class, prioritas dan penerima, percabangan ayah/residu, serta gate penyesuaian masih tersurat di Python. Ini **duplikasi keputusan hukum** yang belum dipindah ke KB; tidak mengklaim bebas hardcode hukum. | NEEDS_EXPERT_REVIEW |
| `resolve_extended` radd/umariyatain | Tidak ada nominal final; harus ada aturan KB final dan penetapan pakar dulu. | NEEDS_EXPERT_REVIEW |
| `calculate_nominal_distribution` | Pembulatan largest remainder, aritmetika, rekonsiliasi; tidak menentukan hak. | IMPLEMENTED_AND_TESTED (unit) |
| `validate_scope` | Daftar kasus tidak tercakup masih Python; konservatif, belum menjadi inferensi OWL. | PARTIALLY_SUPPORTED |
| `resolve_verified_core_family` | Membangun count dari daftar ID yang divalidasi, bukan pecahan; menggunakan kembali jalur Jena agregat lalu memetakan nominal ke ID. Penentuan cakupan keluarga inti masih Python dan **bukan** keputusan final OWL individual. | PARTIALLY_SUPPORTED |

SPARQL tidak memuat `IF` pecahan hukum: `get_inferences()` hanya membaca atribut class (`pembilangBagianHukum`, `penyebutBagianHukum`, `penerimaKelompokHukum`, bobot). Guard konflik mencegah metadata ganda dan pecahan tidak sah. Output lama yang bergantung pada Fuseki baru harus dites lagi setelah restart; tidak menggunakan kelas kandidat individual sebagai keputusan final.
