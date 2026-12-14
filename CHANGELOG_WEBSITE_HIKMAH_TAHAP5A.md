# HIKMAH Tahap 5A — perubahan untuk UAT website

| Berkas | Masalah / perubahan |
|---|---|
| `frontend/warisan-individual.js` | Hasil `FINAL` sebelumnya tetap diikuti “belum ada hak final”. Pisahkan tampilan nominal sukses per ID, pecahan dan total dari alasan nonfinal. Tampilkan rupiah dengan pemisah ribuan. Perbaiki `pattern` HTML pada ID dan ID penghubung untuk browser modern. Formulir mengirim pilihan kebijakan yang sebenarnya; jalur cucu garis putri dan label orang tua penghubung sesuai kontrak API. |
| `frontend/script.js` | Sebelumnya hasil dan kontrol CSP dapat tertinggal setelah edit (termasuk saat validasi native menghentikan submit). Batalkan tampilan lama saat data berubah, kasus dimuat ulang atau form lain dipakai; abaikan respons lama yang datang terlambat. Tampilkan CSP pada hasil agregat `SUCCESS` yang valid, aktifkan pencarian setelah konfirmasi kewajiban, hapus alokasi lama saat nilai residual berubah. Request CSP tetap mengirim fakta awal dan aset tersisa; server memeriksa hak. |
| `frontend/favicon.svg`, `backend/main.py` | Browser meminta `/favicon.ico` dan mendapat 404 saat membuka aplikasi. Sajikan ikon lokal melalui rute tersebut. |
| `engine/warisan.py` | Jalur individual tanpa harta bersih mencoba membaca `reasons` yang tidak disediakan oleh `NO_DISTRIBUTABLE_ESTATE`; akibatnya status bisa berubah menjadi `REASONING_ERROR`. Teruskan status dan informasi harta, disertai alasan tanpa nominal penerima. |
| `tests/e2e/conftest.py`, `tests/e2e/test_website.py`, `tests/e2e/requirements.txt` | Suite pytest + Playwright terpisah dari dependency produksi. Mengisi kontrol browser, memeriksa respons dan hasil DOM, mendeteksi error browser/HTTP, menyimpan screenshot dan log. Fixture keluarga diambil dari tes proyek. |
| `UAT_MANUAL_HIKMAH.md`, `hasil_uji/TEST_REPORT_WEBSITE_HIKMAH_TAHAP5A.md` | Langkah menjalankan ulang, lembar uji pengguna, hasil aktual dan lokasi bukti. |

Tidak ada perubahan aturan OWL/SWRL, rumus zakat, expected historis F01/F04/F05, maupun algoritme alokasi CSP. `jena/reasoning.rules` diregenerasi dengan translator proyek.
