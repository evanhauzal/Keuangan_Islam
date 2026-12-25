# Laporan uji perbaikan warisan — 15 Desember 2026

**Status: ayah+ibu, saudara saja dalam satu garis, dan satu cucu garis putra dengan ayah penghubung wafat kini dapat memperoleh nominal pada dropdown KHI; belum semua kandidat.** Dropdown simulasi akademik telah dihapus. WR62–64 menyediakan premis tertutup, sumber, dan keputusan per-ID di OWL/Jena. Ini kebijakan kalkulasi aplikasi, bukan putusan pengadilan atas perkara nyata.

## Pengujian

| Pemeriksaan | Hasil |
|---|---|
| Uji terarah `tests.test_warisan_final_blocked`, `tests.test_warisan_review_boundaries`, dan tahap 3C–5C | **41 OK** dengan Fuseki aktif. Termasuk tes API bahwa profil simulasi yang dihapus kini ditolak; kontrak `BLOCKED` per-ID diuji menggunakan metadata sintetis (bukan persetujuan hukum). |
| `python -m unittest discover -s tests -p "test_*.py" -q` | **163 tes, 6 FAIL, 1 SKIP.** Enam kegagalan adalah ekspektasi nominal historis F01/F04/F05 dan turunannya pada jalur lama; suite **belum lulus**. |
| `HIKMAH_BROWSER_CHANNEL=chrome` + `python -m pytest tests/e2e/test_website.py -q` dengan server lokal | **32 passed.** Dropdown tidak menawarkan simulasi; tes UI final, review, validasi, CSP, dan zakat lulus. |
| `node --check frontend/warisan-individual.js` | Lulus pemeriksaan sintaks. |
| `python -m unittest tests.test_f01_khi tests.test_tahap2 tests.test_tahap3c tests.test_tahap4 tests.test_tahap5c tests.test_warisan_final_blocked tests.test_warisan_review_boundaries -q` | **49 OK**; termasuk kasus F01 nominal, API, pembulatan, cleanup UUID, penolakan profil lain, dan fakta yang tidak lengkap. |
| Suite Python penuh setelah WR62 | **167 tes, 6 FAIL, 1 SKIP.** Enam kegagalan tetap pada ekspektasi historis format agregat F01/F04/F05 dan turunannya; bukan suite lulus. |
| Suite browser setelah WR62 | **32 passed**; termasuk `test_final-F01` dan verifikasi dropdown akademik tidak tersedia. |
| Uji terarah F01, saudara, cucu, kontrak BLOCKED, review boundaries, dan tahap 2–5C | **70 OK** dengan Fuseki aktif; termasuk kasus negatif orang tua penghubung cucu masih hidup, silsilah tak terverifikasi, saudara silang garis, dan fakta keluarga tak lengkap. |
| Suite Python penuh setelah WR64 | **175 tes, 6 FAIL, 1 SKIP**; enam kegagalan historis format agregat F01/F04/F05 dan turunannya masih ada. |
| Suite browser setelah WR64 | **34 passed**; F01, saudara tunggal, cucu tunggal, review, CSP, dan zakat. |

## Batas hukum dan cakupan

- F01 **individual** ayah+ibu saja dengan fakta lengkap: harta bersih Rp120 juta menghasilkan ayah **Rp60 juta** dan ibu **Rp60 juta**, metode `radd`, `SUCCESS`. Format agregat lama F01 tidak diubah. F04 (ayah+putri), F05 (istri+putri), dan kombinasi istri+putri+saudara belum memiliki keputusan final KHI yang lengkap di KB aktif.
- Satu saudara kandung laki-laki sebagai satu-satunya ahli waris hidup: Rp120 juta dari harta bersih Rp120 juta. Dua saudara seibu: Rp60 juta per ID. Satu cucu garis putra terverifikasi dengan ayah penghubung wafat, tanpa ahli waris hidup lain: Rp120 juta; ayah penghubung tetap tercatat sebagai wafat dan tidak menerima bagian. Sibling campuran kandung/seayah tertentu sebelumnya juga final melalui WR59/60.
- Cucu melalui putri, lebih dari satu cabang cucu, kakek dari ayah, atau campuran lintas garis saudara belum otomatis final. Nenek final hanya pada komposisi terbatas. Penanda hijab WR18 tidak otomatis menjadi keputusan final `BLOCKED` per-ID.
- Tidak ada pembagian Rp tanpa dasar keputusan final KB yang lengkap. Kerabat yang benar-benar tercatat tetap berada dalam roster; alasan dan Rp0 ditampilkan bila ada keputusan hijab final per-ID. Rincian inventaris: [`../CATATAN_PERBAIKAN_WARISAN.md`](../CATATAN_PERBAIKAN_WARISAN.md).
