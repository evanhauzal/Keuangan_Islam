# Laporan Pengujian HIKMAH Tahap 5D — Satu Formulir Warisan Terpadu

## 1. Struktur Formulir Setelah Penggabungan

Halaman [frontend/warisan.html](../frontend/warisan.html) kini hanya menampilkan **satu formulir terpadu** (`#warisan-form` di `#warisan-app`, dikelola oleh [frontend/warisan-individual.js](../frontend/warisan-individual.js)) tanpa formulir agregat terpisah dan tanpa pilihan mode *Ringkas vs Per Orang*:

1. **Bagian 1 — Data Pewaris & Harta:** jenis kelamin pewaris, tanggal perhitungan opsional, sumber nilai harta yang saling eksklusif (*Rincian aset* vs *Total harta sederhana*), chip tambah aset cepat (`+ Rumah`, `+ Mobil`, `+ Uang`, `+ Emas`, `+ Piutang`), tombol `+ Tambah Aset`, daftar utang (`+ Tambah Utang`), biaya pengurusan jenazah, wasiat/kewajiban sah lain, verifikasi kepemilikan/harta bersama/wasiat/pemeriksaan kewajiban (3 status eksplisit), serta ringkasan otomatis perkiraan harta bersih.
2. **Bagian 2 & 3 — Daftar Ahli Waris & Detail Individual:** input cepat berbasis hubungan keluarga + jumlah + `+ Tambahkan` yang menghasilkan ID otomatis unik & stabil (`p1`, `p2`, ...), proteksi batas domain (mis. ayah/ibu maksimal 1, konsistensi pasangan dengan jenis kelamin pewaris), dan panel detail kontekstual per individu (termasuk dropdown *"Anak dari siapa cucu ini?"* beserta status hidup orang tua penghubung).
3. **Bagian 4 — Verifikasi Kelengkapan Keluarga:** pertanyaan Open World Assumption dengan opsi eksplisit `Belum diketahui` / `Ya` / `Tidak` untuk kelengkapan daftar, ahli waris lain, sengketa, orang tua/kakek, dan verifikasi per kategori kerabat (tidak ada auto-fill angka `0` atau `false` dari isian kosong atau dari konfirmasi global).
4. **Bagian 5 — Kebijakan Pemeriksaan:** `KHI_REVIEW`, `KHI_PASAL185_REVIEW`, dan `SUNNI_KLASIK_REVIEW`. (`SUNNI_JUMHUR_RADD` Tahap 5C belum ada di repositori ini sehingga tidak ditampilkan.)
5. **Bagian 6 — Hasil Pembagian Warisan & CSP:** satu tombol submit utama (`Hitung Pembagian Warisan →`), satu panel `#result`, dan panel `#csp` yang aktif hanya saat hasil `SUCCESS`, `valid === true`, dan mode *Rincian aset* digunakan.

---

## 2. Hasil Pengujian Browser (Playwright Live)

Pengujian dijalankan terhadap server FastAPI/Uvicorn lokal (`http://127.0.0.1:8766`) yang terhubung langsung ke Fuseki 5.1.0 (`http://127.0.0.1:3032/hikmah`) menggunakan Microsoft Edge Chromium (`HIKMAH_BROWSER_CHANNEL=msedge`), tanpa mock API atau intersepsi route:

- Perintah: `python -m pytest tests/e2e -v --tb=short --junitxml=hasil_uji/audit/TAHAP5D_BROWSER.xml`
- Hasil aktual: **31 passed, 0 failed, 0 skipped** dalam **53,49 detik**.
- Catatan jaringan & browser ([hasil_uji/browser/network.jsonl](browser/network.jsonl)): **31/31 skenario memiliki `browser_errors: []`** (0 JS exception, 0 console error, 0 request gagal, 0 HTTP ≥ 400).
- Bukti XML: [audit/TAHAP5D_BROWSER.xml](audit/TAHAP5D_BROWSER.xml) dan 31 tangkapan layar di `hasil_uji/browser/screenshots/`.

| Kelompok Uji | Skenario | Hasil |
|---|---|---|
| Formulir terpadu & ID stabil | `test_unified_form_structure_quick_add_and_stable_ids` (1 form, 1 tombol submit, quick-add 3 anak → `p1,p2,p3`, hapus `p2` lalu tambah → `p4`, tolak 2 ayah, kalkulasi aset/utang/biaya) | PASS |
| Detail cucu & review | `test_grandchild_parent_linking_and_review` (`p1` anak perempuan wafat + `p2` cucu garis putri + `KHI_PASAL185_REVIEW`) | PASS |
| Reasoning final (live) | `test_final[A]`, `test_final[B]`, `test_final[C]`, `test_final[D1]`, `test_final[D2]`, `test_final[A-mobile]` | 6/6 PASS |
| Kasus non-final / batas | `F01`, `F04`, `F05`, `count` (`INFERENCE_CONFLICT`), `deceased`, `unknown` (`INCOMPLETE_DATA` + tombol lompat), `outside` (`OUT_OF_SCOPE`), `policy` (`NEEDS_EXPERT_REVIEW`), `empty-estate` (`NO_DISTRIBUTABLE_ESTATE`) | 9/9 PASS |
| Validasi lokal (0 POST) | `empty`, `negative-asset`, `text-asset`, `duplicate-asset` | 4/4 PASS |
| CSP & invalidasi hasil | `test_csp[desktop]`, `test_csp[mobile]`, `test_csp_with_debt_and_invalidate_final` | 3/3 PASS |
| Regresi Zakat | `mal`, `mal-mobile`, `trade`, `trade-mobile`, `below`, `mal-invalid`, `trade-invalid` | 7/7 PASS |

---

## 3. Hasil Pengujian Warisan (Browser & API)

- **A (Istri + Anak laki-laki, desktop & mobile):** `SUCCESS`, `p1` `1/8` (`Rp 15.000.000`), `p2` `7/8` (`Rp 105.000.000`), total `Rp 120.000.000`.
- **B (1 Saudara kandung laki-laki + 2 Saudara kandung perempuan):** `SUCCESS`, `Rp 60.000.000`, `Rp 30.000.000`, `Rp 30.000.000`.
- **C (1 Saudara seayah laki-laki + 2 Saudara seayah perempuan):** `SUCCESS`, `Rp 60.000.000`, `Rp 30.000.000`, `Rp 30.000.000`.
- **D1 & D2 (Kasus nenek Tahap 3E):** `SUCCESS`, saudara seibu masing-masing `Rp 20.000.000`, saudari kandung `Rp 60.000.000`, 1 nenek `Rp 20.000.000` (D1) atau 2 nenek masing-masing `Rp 10.000.000` (D2).
- **Review & Tidak Lengkap:** `F01`, `F04`, `F05`, cucu garis putri (`KHI_PASAL185_REVIEW`), kerabat wafat, dan `SUNNI_KLASIK_REVIEW` tetap `NEEDS_EXPERT_REVIEW` tanpa nominal rupiah. Fakta `Belum diketahui` tidak dianggap nol dan menghasilkan `INCOMPLETE_DATA` dengan pesan *"Data keluarga belum lengkap untuk menentukan pembagian final."* beserta tombol lompat ke bagian terkait.

---

## 4. Hasil Pengujian Aset dan CSP

- **Unit & Integrasi CSP (`tests/test_csp.py`):** **6/6 PASS** (`0,508s`), mencakup 4 tes agregat lama dan 2 tes baru jalur individual (`test_individual_pathway_csp_and_id_matching`, `test_individual_csp_rejects_mismatched_recipient_ids`).
- **API (`tests/test_api.py`):** **7/8 PASS**; `test_individual_api_and_csp_recomputes` lulus (aset + utang + rekomendasi CSP per ID `p1`/`p2` + penolakan `penerima_ids` tidak cocok), sementara `test_aul_radd` gagal sesuai baseline historis F05.
- **Browser CSP (`test_csp[desktop]`, `test_csp[mobile]`, `test_csp_with_debt_and_invalidate_final`):**
  - Contoh kasus (`Rumah` Rp300 juta, `Mobil` Rp150 juta, `Uang tunai` Rp150 juta, 2 putra `p1` & `p2`) → `SUCCESS` → setelah centang konfirmasi kewajiban selesai → CSP mengembalikan `OPTIMAL`/`FEASIBLE` dengan `id` penerima `['p1', 'p2']`, alokasi barang masing-masing 1 kali, uang ≥ 0, dan total masing-masing Rp300 juta.
  - Skenario aset + utang (`Uang tunai` Rp200 juta - `Utang toko` Rp50 juta + aset fisik → harta bersih Rp600 juta, residual tunai disesuaikan menjadi Rp150 juta) → `OPTIMAL`/`FEASIBLE` sesuai hak per ID.
  - Perubahan input setelah `SUCCESS` langsung menghapus nominal lama dan tombol/panel CSP.

---

## 5. Hasil Pengujian Responsif

- Diuji pada viewport desktop (`1280×900`) dan mobile sentuh (`390×844`) untuk skenario final (`test_final[A]`, `test_final[A-mobile]`), CSP (`test_csp[desktop]`, `test_csp[mobile]`), serta Zakat Mal & Zakat Perdagangan.
- Seluruh halaman responsif lulus pemeriksaan `document.documentElement.scrollWidth <= innerWidth` tanpa overflow horizontal.

---

## 6. Hasil Regresi Backend

Dijalankan setelah perubahan kode terakhir terhadap Fuseki 5.1.0 aktif (`99` aturan SWRL terjemahan Jena):

| Perintah | Hasil Aktual |
|---|---|
| `.\.venv\Scripts\python.exe tests/test_reasoning.py` | **31/31 PASS** |
| `.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -q` | **Ran 140 tests in 53.938s — FAILED (failures=6, skipped=1)** |

Rincian 6 kegagalan historis yang sudah ada sejak Tahap 4/5A (tidak diubah karena merupakan batas kebijakan KB):
1. `test_api.APITests.test_aul_radd` (F05 → `NEEDS_EXPERT_REVIEW`)
2. `test_warisan.IntegrationLanjutan.test_F01` (`NEEDS_EXPERT_REVIEW`)
3. `test_warisan.IntegrationLanjutan.test_F04` (`NEEDS_EXPERT_REVIEW`)
4. `test_warisan.IntegrationLanjutan.test_F05` (`NEEDS_EXPERT_REVIEW`)
5. `test_warisan.IntegrationLanjutan.test_advanced_hijab_and_rounding` (`NEEDS_EXPERT_REVIEW`)
6. `test_warisan.IntegrationLanjutan.test_legacy_opt_in` (`NEEDS_EXPERT_REVIEW`)

Satu test diskip (`SroiqDlInference` di `tests/test_sroiq.py`) karena pustaka Protégé/OWLAPI lokal tidak tersedia. **Tidak ada kegagalan regresi baru.**

---

## 7. Masalah yang Ditemukan & Diperbaiki

1. **CSP sebelumnya hanya membaca `pembagian` kelompok:** `engine/csp_solver.py` sebelumnya memberi label generik `"Anak laki-laki 1"` dan tidak memvalidasi kecocokan ID penerima jalur individual. Diperbaiki dengan memvalidasi `pembagian_individual` terhadap `original['ahli_waris']`, merekonsiliasi terhadap `pembagian`, memvalidasi opsional `penerima_ids`, dan menyertakan `id` + `hubungan` di output `alokasi`.
2. **Hasil individual `SUCCESS` belum menyertakan `inferensi` dan `trace`:** `resolve_final_individual_decisions` di `engine/warisan.py` diperluas agar mengembalikan bukti ayat (`inferensi`) dan `trace` penalaran untuk ditampilkan di Bagian 6.
3. **Konsistensi pasangan pada jalur individual:** `validate_individual_input` kini memeriksa konsistensi pasangan (`suami`/`istri`) terhadap `jenis_kelamin_pewaris` serta batas jumlah pasangan, setara dengan jalur agregat.
4. **Deteksi server lama pada port 8765 selama QA lokal:** Ditemukan proses eksternal sudah memakai port 8765 dengan kode backend lama; pengujian live E2E dipastikan berjalan pada proses Uvicorn baru (`127.0.0.1:8766`).

---

## 8. Keterbatasan yang Tersisa

- Pembagian aset fisik CSP hanya aktif ketika pengguna memilih **Rincian aset** (bukan *Total harta sederhana*).
- Kasus yang belum memiliki keputusan final di KB (`F01`, `F04`, `F05`, cucu, kakek tanpa anak, saudara tunggal, kebijakan klasik, serta profil `SUNNI_JUMHUR_RADD` yang belum ada di repo) tetap berstatus `NEEDS_EXPERT_REVIEW` tanpa nominal maupun CSP.
- Pengujian browser dilakukan di Microsoft Edge Chromium headless lokal pada dua ukuran viewport (`1280×900` dan `390×844`), belum mencakup Safari/Firefox atau perangkat fisik.
