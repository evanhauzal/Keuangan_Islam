# Matriks kasus dan kontrol Tahap 3E

| Kasus | Premis/hasil Jena nyata | Output & bukti |
|---|---|---|
| Dua seibu (laki-laki+perempuan), satu saudari kandung, nenek ibu **atau** nenek ayah | WR28 `BagianSaudaraSeibuSepertigaKolektif` di dua ID, WR29 `BagianSaudaraKandungPerempuanSetengah`, WR44 `BagianNenekSeperenamKandidat`; WR53 `KasusSaudaraNenekSeimbangFinal`, WR54/55/56 hak final. | **SUCCESS**, Rp20+20+60+20 dari Rp120. `test_final_one_or_two_grandmothers_collective`; SPARQL JSON kasus 1/2. |
| Komposisi sama, dua nenek berbeda garis | WR51A/B `BagianNenekSeperenamKolektifKandidat` masing-masing; WR53 marker **setelah kedua kelas tersedia**, WR56 per ID; metadata nenek Tirmidzi terpisah KHI. | **SUCCESS**, Rp20+20+60+10+10; bukan 1/6 untuk setiap nenek. Probe JSON/SPARQL. |
| Tanpa nenek; dua nenek satu garis; satu saudara seibu meninggal | WR53 tidak berlaku, atau count/identitas konflik; tidak ada radd/ashabah final. | Tanpa nominal; `test_absent_grandmother_radd_and_duplicate_lines_stay_candidate`. |
| Fakta hilang/salah: jumlah saudara seayah/nenek, kondisi nenek false, saudara tidak terverifikasi, penghalang dilaporkan, ayah/kakek hidup, wasiat, kebijakan Sunni, kerabat luar cakupan | WR53 tidak terinferensi, atau validasi `INFERENCE_CONFLICT` / review / out-of-scope. | Tanpa nominal; `test_missing_or_conflicting_facts_cannot_finalize`. |
| Tambahan ibu, ayah, putra, kakek, saudara kandung lelaki, saudari seayah | Count/boolean/kelas kerabat menahan marker; WR23 ibu memblokir nenek. | Tidak final; kontrol negatif live di `test_missing_or_conflicting_facts_cannot_finalize`. |
| Seibu tunggal, kandung perempuan 1/2/2/3, seayah perempuan 1/2/2/3, kandung/seayah lelaki ashabah | WR27/29/30/32/33/31/35 masih hanya kandidat. | Tanpa nominal; `test_single_siblings_and_seayah_ashabah_stay_candidate`. |
| Metadata satu nenek hilang atau pecahan dimanipulasi (subclass klien, **bukan** sumber live) | Marker Jena live tetap ada; proyektor mendeteksi penerima tidak lengkap atau total !=1. | Tidak final; `test_missing_decisions_and_conflicting_metadata_fail_closed`. |
| API harta Rp121 dua nenek, API fakta negatif | SPARQL → Python `Fraction` dan largest remainder → FastAPI; fakta wajib hilang tidak boleh final. | Total 121 direkonsiliasi, bagian nenek kolektif Rp20; `test_api_and_fractional_rupiah_rounding`. |
| URI sementara | Probe memanggil INSERT, SELECT, DELETE, ASK; produk juga membersihkan UUID. | Semua `cleanup_ask=false`; `hasil_uji/audit/TAHAP3E_LIVE_SPARQL.json`. |
| F01/F04/F05 dan tiga FAIL turunan | Tidak mengaktifkan marker final Tahap 3E; dasar belum divalidasi. | `NEEDS_EXPERT_REVIEW`, tanpa nominal; enam FAIL historis di `TAHAP3E_FINAL_SUITE.txt`. |

Pemeriksaan ZK/CSP, CSP API dan seluruh regresi lain ada di `../TEST_REPORT_WARISAN_TAHAP3E.md`. Tidak ada nominal untuk ashabah bil ghair/ma'al ghair atau prioritas kakek bersama saudara tanpa persetujuan kebijakan.
