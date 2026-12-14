# Changelog HIKMAH Tahap 5D — Satu Formulir Warisan Terpadu

## Ringkasan Perubahan

Tahap 5D menyatukan halaman konsultasi warisan ([frontend/warisan.html](frontend/warisan.html)) dari dua formulir terpisah (agregat `#form` dan individual `#individual-form`) menjadi **satu formulir terpadu** berbasis jalur individual (`ahli_waris`) dengan input kerabat dinamis, daftar aset/utang, verifikasi keluarga eksplisit (Open World Assumption), dan integrasi distribusi aset CSP.

## Berkas yang Diubah dan Ditambahkan

| Berkas | Perubahan |
|---|---|
| `frontend/warisan.html` | Menghapus pembagian `#app` dan `#individual-app`; menggantinya dengan satu kontainer `#warisan-app` yang hanya memuat `/static/warisan-individual.js`. |
| `frontend/warisan-individual.js` | Implementasi ulang penuh satu alur konsultasi 6 bagian: (1) data pewaris, rincian aset/total harta sederhana eksklusif, daftar utang, biaya, dan ringkasan harta bersih otomatis; (2) input kerabat cepat (`+ Tambahkan` berdasarkan hubungan & jumlah) dengan ID otomatis stabil (`p1`, `p2`, ...); (3) panel detail individual kontekstual (termasuk pilihan orang tua penghubung cucu berbahasa manusiawi); (4) verifikasi kelengkapan keluarga 3-status eksplisit (`Belum diketahui` / `Ya` / `Tidak`) per kategori; (5) kebijakan pemeriksaan aktual backend; (6) panel hasil tunggal + alokasi aset CSP per ID. |
| `frontend/style.css` | Menambahkan gaya responsif untuk `.mode-switch`, `.quick-bar`, `.chips`, `.heir-card`, `.pill`, `.field-error`, `.summary-box`, `.status-badge`, `.warn-box`, dan `.jump-btn` tanpa mengubah tema visual HIKMAH. |
| `engine/warisan.py` | Menambahkan validasi konsistensi pasangan terhadap `jenis_kelamin_pewaris` pada `validate_individual_input`; menyertakan `inferensi` (dalil ayat) dan `trace` pada hasil `SUCCESS` jalur individual; menjaga konteks `kandidat`/`kebijakan_hukum`/`case_uri` dan alasan saat `NO_DISTRIBUTABLE_ESTATE`. |
| `engine/csp_solver.py` | Memperluas `distribute_assets` agar mendukung hasil jalur individual (`pembagian_individual`) dengan pencocokan `id` dan `hubungan` penerima, rekonsiliasi terhadap `pembagian`, validasi opsional `penerima_ids`, serta mempertahankan kompatibilitas penuh mode agregat lama. |
| `tests/test_csp.py` | Menambah pengujian `test_individual_pathway_csp_and_id_matching` dan `test_individual_csp_rejects_mismatched_recipient_ids`. |
| `tests/test_api.py` | Menambah pemeriksaan `/static/warisan-individual.js` dan pengujian `test_individual_api_and_csp_recomputes` untuk alur individual + utang + CSP + validasi ID penerima. |
| `tests/e2e/test_website.py` | Memperbarui suite Playwright E2E menjadi 31 skenario untuk satu formulir terpadu (struktur 1 form/1 submit, quick-add & ID stabil, detail cucu, reasoning A/B/C/D1/D2, non-final/review/incomplete/out-of-scope, validasi lokal, CSP desktop/mobile + utang + invalidasi hasil lama, serta regresi Zakat). |
| `CHANGELOG_UI_TERPADU_TAHAP5D.md`, `hasil_uji/TEST_REPORT_UI_TERPADU_TAHAP5D.md`, `UAT_MANUAL_HIKMAH_TERPADU.md` | Dokumentasi perubahan, laporan hasil uji aktual, dan panduan UAT manual formulir terpadu. |

## Dua Formulir Lama yang Digabung

1. **Formulir agregat (`#form` di `frontend/script.js` saat dipanggil dari `warisan.html`)**: sebelumnya mengelola input jumlah keluarga inti, daftar aset/utang, biaya, serta panel CSP (`/api/csp/distribusi-aset`). Halaman `zakat-mal.html` dan `zakat-perdagangan.html` tetap menggunakan `frontend/script.js` tanpa perubahan.
2. **Formulir individual (`#individual-form` di `frontend/warisan-individual.js`)**: sebelumnya mengelola input kerabat per orang dan kebijakan pemeriksaan dengan nilai harta tunggal tanpa rincian aset fisik/utang maupun CSP.

Sekarang seluruh alur warisan di browser memakai **jalur individual** sebagai payload kanonis ke `POST /api/warisan`, sementara endpoint backend tetap mempertahankan kompatibilitas jalur agregat untuk pengujian dan pemanggil API lama.

## Fitur Baru & Fitur yang Dipertahankan

- **Dipertahankan:** rincian aset (`barang`, `uang`, `emas`, `piutang`), daftar utang, biaya jenazah, kewajiban sah lain, tombol contoh kasus sintetis (`Muat Contoh Kasus`), pembagian aset utuh CP-SAT (`distribute_assets`), pembatalan otomatis hasil lama & tombol CSP ketika input berubah, serta pagar server-side (`forbidden` dan rekomputasi hak di `/api/csp/distribusi-aset`).
- **Baru:** satu sumber nilai harta aktif (toggle *Rincian aset* vs *Total harta sederhana* agar harta tidak terhitung ganda), chip tambah cepat aset, tambah banyak ahli waris sekaligus dengan ID otomatis stabil (`p1`, `p2`, ...), detail kontekstual per jenis hubungan, dropdown verifikasi keluarga 3-status (`Belum diketahui` / `Ya` / `Tidak`) per kategori tanpa auto-fill angka `0`/`false`, serta tombol lompat ke bagian yang belum lengkap saat `INCOMPLETE_DATA`.

## Bukti Tidak Ada Perubahan Aturan Hukum

- Berkas ontologi `HIKMAH_SROIQD_Warisan_Tahap2.owl`, aturan terjemahan `jena/reasoning.rules`, translator `scripts/swrl_to_jena.py`, `jena/hierarchy.rules`, dan `engine/jena_service.py` **tidak diubah**.
- Tidak ada cabang aturan faraid baru di JavaScript maupun Python; seluruh penentuan bagian, hijab, aul, radd, dan kelayakan tetap berasal dari Fuseki/Jena.
- Kebijakan `SUNNI_JUMHUR_RADD` (Tahap 5C) belum tersedia pada repositori ini sehingga sengaja tidak ditampilkan pada dropdown kebijakan.
