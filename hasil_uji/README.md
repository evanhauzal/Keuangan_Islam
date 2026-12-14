# Hasil pengujian dan eksperimen

- `TEST_REPORT*.md`: laporan pengujian, termasuk hasil historis dan batasnya.
- `audit/`: matriks audit, bukti SPARQL, log suite, validasi OWL, dan keluaran probe.
- `browser/screenshots/`: tangkapan layar Playwright per skenario.
- `browser/network.jsonl`: log jaringan/browser yang ditambahkan pada tiap eksekusi tes E2E.

Jalankan perintah uji dari **root proyek**. Laporan historis tidak menyatakan pengujian telah dijalankan ulang setelah berkas dipindahkan. Script audit tetap di `../audit/`, fixture browser di `../tests/e2e/`, dan backup ontologi di `../audit/backups/`. `../graphify-out/` adalah data tooling dan tidak termasuk hasil uji proyek.
