# Perbaikan tanggal simpanan dan bukti haul Zakat Mal

## Perilaku yang diperbaiki

- Formulir `frontend/script.js` membedakan **tanggal pertama memiliki aset simpanan** dari **awal periode nisab berkelanjutan**, yang dihitung berdasarkan riwayat harian. Hasil menampilkan awal periode dan perkiraan genap tahun Hijriah dari respons engine, bukan tanggal hasil tebakan frontend.
- Pilihan `Pribadi` pada Zakat Mal hanya tersedia untuk `Barang` pemakaian pribadi (aturan AS06). `Uang` dan `Emas` memakai `Simpanan` (AS01/AS02). `Piutang` tidak ditampilkan di formulir Zakat Mal karena belum memiliki klasifikasi pada profil ini; Zakat Perdagangan tetap tidak berubah. Kadar dan berat emas hanya terlihat untuk aset emas, sedangkan tanggal milik disembunyikan/direset pada barang pribadi.
- `engine/zakat.py` mencocokkan tanggal mulai milik setiap aset kandidat basis dengan hari pertama riwayat gabungan yang telah lolos validasi hariannya. Bila aset terpisah baru dimiliki setelah awal riwayat, hasil `INCOMPLETE_DATA` **tanpa nominal zakat**; nilai minimum gabungan sebelum tanggal milik tidak dapat dibuktikan sebagai milik aset tersebut. Aset barang pribadi yang dikecualikan tidak memblokir riwayat simpanan lama.
- Setoran baru **dalam aset simpanan yang sudah ada** tidak me-reset haul; riwayat minimum harian menentukan apakah nisab tetap berlanjut. Jatuhnya nilai di bawah nisab tetap me-reset periode sebagaimana sebelumnya. Tidak ada perubahan AS01–AS07, ZK01, nisab 85 gram, atau perhitungan 2,5%.

**Batas disengaja:** format riwayat saat ini hanya memuat minimum basis gabungan, belum bukti harian terpisah untuk aset yang masuk belakangan. Kasus itu memerlukan review ahli; jangan memundurkan tanggal milik atau membuat riwayat semu agar keluar nominal. Semua riwayat dan harga berasal dari input pengguna, bukan verifikasi eksternal.

## Hasil uji (Fuseki kembali aktif, server uji 8767)

- `python -m unittest tests.test_zakat -q`: **37/37 OK**, meliputi aset uang/emas yang baru dimiliki, aset kedua di tengah periode, barang pribadi yang baru dibeli tidak memblokir haul simpanan, lebih dari satu simpanan yang dimiliki sebelum riwayat, setoran ke tabungan lama, dan tabungan awal di bawah nisab.
- `python -m pytest tests/e2e -q`: **38/38 PASS**, termasuk form Zakat Mal desktop/mobile, pilihan jenis/tujuan yang sesuai, tampilan awal haul, kasus tanggal milik melampaui awal riwayat, serta regresi warisan/perdagangan.
- Suite Python penuh `python -m unittest discover -s tests -p "test_*.py" -q`: **152 metode, enam FAIL historis warisan yang sama, satu SKIP**; bukan PASS. Bukti: [`audit/ZAKAT_HAUL_PYTHON.txt`](audit/ZAKAT_HAUL_PYTHON.txt).
- `node --check frontend/script.js`, `python -m py_compile`, dan `git diff --check` tidak menghasilkan kesalahan sintaks/whitespace. Versi URL skrip di `frontend/zakat-mal.html` diperbarui agar browser tidak memakai berkas cached.
