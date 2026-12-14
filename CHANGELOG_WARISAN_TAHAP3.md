# Changelog warisan Tahap 3 — 2 Desember 2026 (parsial)

- `HIKMAH_SROIQD_Warisan_Tahap2.owl`: metadata pecahan kelas WR01–06, WR09–11 dan WR16 serta bobot anak WR07; deklarasi properti nasab. Tidak ada SWRL lama yang dihapus/diubah; tetap 75 aturan. Angka dan sumber pasal untuk kelompok ini: KHI Pasal 176–180; WR16 masih memerlukan kajian kebijakan fikih/KHI.
- `engine/jena_service.py`: SPARQL membaca metadata kelas yang benar-benar terinferensi; kandidat individual tetap terpisah dari inferensi kasus.
- `engine/warisan.py`: pecahan tetap dan bobot anak tidak lagi ditentukan dari literal hukum Python; metadata wajib unik/valid dan gagal tertutup. Umariyatain, ayah tanpa keturunan, dan radd kini ditahan untuk pemeriksaan ahli. Cucu generasi dua harus memiliki ID ayah yang tercatat dan nasab terverifikasi; kerabat meninggal tidak dibuat kandidat. Jalur individual khusus keluarga inti dengan fakta lengkap memproyeksikan count ke kasus agregat Jena baru, lalu mengaitkan nominal hasilnya ke ID; jalur kandidat lainnya tetap tidak final. Respons membedakan data kurang, luar cakupan, terhalang, konflik, dan koneksi gagal.
- `frontend/warisan-individual.js`: entri jalur ayah cucu dan generasi, count eksplisit pasangan; status bukan-final ditampilkan tanpa nominal, `SUCCESS` menampilkan nominal per ID. CSP tetap gated `SUCCESS`.
- `backend/main.py`: menolak input yang berusaha memasukkan `pembagian_individual`, bagian total/per orang, atau metode pembagian; keputusan hanya dari server.
- `tests/test_tahap3.py`: pengujian metadata, konflik, bobot, silsilah, keputusan tidak final, API/CSP mock.
- `jena/reasoning.rules`: diregenerasi tanpa perubahan jumlah aturan (75/75); metadata berada di OWL, bukan di rules generated.

**Kompatibilitas:** expected historis Tahap 2 untuk radd/umariyatain kini tidak berlaku secara hukum sampai divalidasi; expected test lama tidak diubah. Zakat tidak disentuh dalam Tahap 3.
