# Audit domain-code Tahap 3D

Tidak mengklaim Python bebas keputusan hukum. Perbandingan dengan [`HARDCODE_AUDIT_TAHAP3C.md`](HARDCODE_AUDIT_TAHAP3C.md):

| Lokasi | Temuan aktual 3D | Pengaruh / status |
|---|---|---|
| `engine/warisan.py:RELATION_CLASSES`, `validate_individual_input` | Menambah `cucu_laki_laki_garis_putri`/`cucu_perempuan_garis_putri` → `CucuDariAnakPerempuan`, verifikasi ibu penghubung (`anak_perempuan`), ID, generasi 2, pilihan kebijakan eksplisit. `KHI_PASAL185_REVIEW` hanya untuk cucu tercatat. | Pemeriksaan struktur data, **tidak** menetapkan hak KHI 185. Semula garis ini tak dapat dimodelkan; kini kandidat Jena. |
| `build_individual_facts` | Mengirim `kebijakanPasal185Dipilih=true` **hanya** bila dipilih, atau `kebijakanKlasikDipilih=true` bila dipilih. WR52 membaca pilihan KHI+hubungan ibu terverifikasi. | Keputusan review berada di KB, berbeda dari klaim hak final; ketiadaan triple tidak berarti false. |
| `resolve_verified_core_family` dan `calculate_inheritance` agregat | Jalur final KHI inti sekarang menolak `kebijakan_hukum` selain `KHI_REVIEW`; sebelumnya kebijakan alternatif yang diberikan pemanggil dapat menghasilkan nominal lewat jalur KHI biasa. | **Perbaikan bug keamanan kebijakan**, fail-closed. Tidak menambahkan hardcode fraksi. Pilihan kebijakan klasik tidak otomatis mendapat bagian waris KHI. |
| `resolve_extended` F01/F04/F05, `needed`, residu ayah | Expected class dan prioritas residu anak/ayah masih dipilih dengan cabang Python, walaupun pecahan tetap berasal dari OWL. F01/F04 diblok sebelum residu; F05 tanpa marker radd pasangan. | **Sisa hardcode hukum masih signifikan.** Tidak dipindah ke SPARQL atau dibuat rule palsu: kasus F01/F04/F05 membutuhkan persetujuan kebijakan lebih dahulu. |
| `resolve_inferred_shares`, `FIXED`, `validate_scope` | Map nama kelas→kode dan checklist premis, penghalang serta lingkup masih Python. | Sejumlah guard melindungi dari hasil tak lengkap; beberapa duplikasi domain belum dieliminasi. |
| `distribute_residue`/`calculate_nominal_distribution` | Bobot WR07 dari metadata OWL, Python `Fraction`, pembulatan, ID dan rekonsiliasi nominal. | Aritmetika di Python memang desain; `test_son_daughter_parent_spouse_2_to_1_individual` positif dan count-konflik negatif. |
| `engine/jena_service.py` | SPARQL metadata bagian, penerima radd, kebijakan, kelas kasus dan per individual. | Tidak diubah 3D; query tidak memilih fikih. WR52 muncul sebagai `penanda_kasus`. |
| `backend/main.py` | Mengirim status dari engine ke API, tidak ada peraturan F01/F04/F05 baru. | `test_api` untuk kasus sah/CSP/zakat lulus; test gabungan F05 masih FAIL, didokumentasikan. |

Syarat untuk pengurangan hardcode berikutnya: KB harus menginferensi **entitlement final**, tidak cukup `Bagian…Kandidat` atau WR12 residu umum. Perlu metadata penerima, sumber, premis lengkap, pengecualian dan prioritas lintas keluarga, kemudian SPARQL membaca keputusan tanpa menurunkannya dari nama class di Python. Gate jangan dilonggarkan agar tes historis lulus.
