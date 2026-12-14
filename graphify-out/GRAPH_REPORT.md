# Graph Report - EKONOMI-ISLAM  (2026-11-20)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 292 nodes · 746 edges · 12 communities (11 shown, 1 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 32 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8e4121fc`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- calculate_inheritance
- zakat.py
- IntegrationLanjutan
- test_api.py
- base
- main.py
- JenaService
- script.js
- test_reasoning.py
- swrl_to_jena.py
- fuseki

## God Nodes (most connected - your core abstractions)
1. `calculate_inheritance()` - 46 edges
2. `JenaService` - 34 edges
3. `base()` - 30 edges
4. `IntegrationZakat` - 27 edges
5. `IntegrationLanjutan` - 24 edges
6. `fixture()` - 23 edges
7. `calculate_zakat()` - 20 edges
8. `calculate_zakat_mal()` - 20 edges
9. `UnitWarisan` - 18 edges
10. `JenaError` - 18 edges

## Surprising Connections (you probably didn't know these)
- `IntegrationWarisan` --uses--> `JenaError`  [INFERRED]
  tests/test_warisan.py → engine/jena_service.py
- `IntegrationWarisan` --uses--> `JenaService`  [INFERRED]
  tests/test_warisan.py → engine/jena_service.py
- `UnitWarisan` --uses--> `JenaService`  [INFERRED]
  tests/test_warisan.py → engine/jena_service.py
- `IntegrationLanjutan` --uses--> `JenaService`  [INFERRED]
  tests/test_warisan.py → engine/jena_service.py
- `IntegrationZakat` --uses--> `JenaError`  [INFERRED]
  tests/test_zakat.py → engine/jena_service.py

## Import Cycles
- None detected.

## Communities (12 total, 1 thin omitted)

### Community 0 - "calculate_inheritance"
Cohesion: 0.11
Nodes (20): adjust_aul(), boolean(), build_rdf_facts(), calculate_fixed_shares(), calculate_inheritance(), calculate_net_estate(), calculate_nominal_distribution(), distribute_residue() (+12 more)

### Community 1 - "zakat.py"
Cohesion: 0.14
Nodes (18): JenaConnectionError, build_zakat_rdf(), calculate_haul(), calculate_nisab(), calculate_zakat(), classify_assets(), day(), deductible_debts() (+10 more)

### Community 2 - "IntegrationLanjutan"
Cohesion: 0.11
Nodes (9): IntegrationLanjutan, get_inferences(), insert_facts(), insert_facts(), get_inferences(), insert_facts(), insert_facts(), get_inferences() (+1 more)

### Community 3 - "test_api.py"
Cohesion: 0.13
Nodes (4): distribute_assets(), APITests, case(), CSPTests

### Community 4 - "base"
Cohesion: 0.19
Nodes (8): calculate_zakat_mal(), calculate_zakat_perdagangan(), base(), history(), IntegrationZakat, insert_facts(), insert_facts(), insert_facts()

### Community 5 - "main.py"
Cohesion: 0.15
Nodes (12): csp(), CSPRequest, Facts, forbidden(), health(), home(), mal(), page() (+4 more)

### Community 6 - "JenaService"
Cohesion: 0.20
Nodes (4): JenaError, JenaService, get_inferences(), get_inferences()

### Community 7 - "script.js"
Cohesion: 0.15
Nodes (18): addAsset(), addDebt(), app, checkbox(), checked(), checkedOutside(), collect(), detail() (+10 more)

### Community 8 - "test_reasoning.py"
Cohesion: 0.20
Nodes (9): aset(), ask(), change(), main(), metadata(), request(), run(), update() (+1 more)

### Community 9 - "swrl_to_jena.py"
Cohesion: 0.30
Nodes (7): convert(), atom(), term(), main(), one(), rdf_list(), TranslationError

### Community 10 - "fuseki"
Cohesion: 0.22
Nodes (8): ADMIN_PASSWORD, environment, image, ports, volumes, name, services, fuseki

## Knowledge Gaps
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `calculate_inheritance()` connect `calculate_inheritance` to `zakat.py`, `IntegrationLanjutan`, `test_api.py`, `main.py`, `JenaService`, `test_reasoning.py`?**
  _High betweenness centrality (0.186) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `JenaService` (e.g. with `build_rdf_facts()` and `build_zakat_rdf()`) actually correct?**
  _`JenaService` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `calculate_inheritance` be split into smaller, more focused modules?**
  _Cohesion score 0.10693877551020409 - nodes in this community are weakly interconnected._
- **Why does `JenaService` connect `JenaService` to `calculate_inheritance`, `zakat.py`, `IntegrationLanjutan`, `base`, `main.py`, `test_reasoning.py`?**
  _High betweenness centrality (0.162) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `IntegrationZakat` (e.g. with `JenaError` and `JenaService`) actually correct?**
  _`IntegrationZakat` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `zakat.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13655761024182078 - nodes in this community are weakly interconnected._
- **Why does `IntegrationLanjutan` connect `IntegrationLanjutan` to `calculate_inheritance`, `test_api.py`, `JenaService`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._