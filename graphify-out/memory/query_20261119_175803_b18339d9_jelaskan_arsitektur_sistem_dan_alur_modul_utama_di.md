---
type: "query"
date: "2026-11-19T17:58:03.637471+00:00"
question: "Jelaskan arsitektur sistem dan alur modul utama di proyek ini"
contributor: "graphify"
outcome: "useful"
source_nodes: ["calculate_inheritance()", "JenaService", "calculate_zakat()", "distribute_assets()", "backend/main.py", "engine/warisan.py", "engine/zakat.py", "engine/jena_service.py"]
---

# Q: Jelaskan arsitektur sistem dan alur modul utama di proyek ini

## Answer

Arsitektur HIKMAH adalah monolit berlapis dengan reasoner eksternal: frontend statis (HTML/CSS/JS) -> FastAPI (backend/main.py) -> engine domain (warisan.py, zakat.py, csp_solver.py) -> klien SPARQL tunggal (jena_service.py) -> Fuseki/Jena (OWL 1.696 triple, 31 SWRL diterjemahkan menjadi 31 Jena rules + 1 hierarchy rule, GenericRuleReasoner forwardRETE). Prinsip inti: Jena menentukan kelas hukum, Python hanya melakukan aritmetika eksak dan orkestrasi; tidak ada fallback hukum saat Fuseki gagal. Alur waris dua tahap: validasi/cakupan -> harta bersih -> RDF fakta kasus UUID -> tahap 1 inferensi WR01-WR13 + ayat -> Python menghitung Fraction bagian tetap dan memverifikasi snapshot -> tahap 2 menulis pembilang/penyebut -> Jena menyimpulkan AulLayak/RaddLayak/penerima radd -> Python menerapkan aul/ashabah/residu ayah/radd, pembulatan largest remainder -> cleanup finally. Alur zakat dua tahap: klasifikasi AS01-AS07 -> basis/nisab 85 gram/haul hijriah/utang -> tahap 2 menulis status boolean -> ZK01 -> 2,5% jika wajib, selain itu nominal null. CSP: server menghitung ulang warisan, memvalidasi aset residual, lalu CP-SAT 5 detik mengalokasikan aset fisik utuh dan uang integer. Graph code-only (292 node, 746 edge, 12 komunitas, 96% EXTRACTED, commit 8e4121fc) menunjukkan dua jembatan struktural: calculate_inheritance() (betweenness 0,186, 46 edge) dan JenaService (0,162, 34 edge); backend/main.py tipis (csp/warisan/mal/perdagangan masing-masing 6-7 edge); 132 dari 292 node adalah tes, dan 5 dari 10 god nodes (base(), fixture(), IntegrationZakat, IntegrationLanjutan, UnitWarisan) adalah scaffolding tes, bukan modul produksi. Tidak ada import cycle. Batas: lock hanya per proses, tanpa autentikasi/persistensi, ontologi dan fakta kasus berbagi base graph, throughput rendah karena panggilan HTTP sinkron 30 detik.

## Outcome

- Signal: useful

## Source Nodes

- calculate_inheritance()
- JenaService
- calculate_zakat()
- distribute_assets()
- backend/main.py
- engine/warisan.py
- engine/zakat.py
- engine/jena_service.py