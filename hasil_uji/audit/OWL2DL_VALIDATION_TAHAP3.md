# Validasi OWL 2 DL — 2 Desember 2026

Sumber aktif `HIKMAH_SROIQD_Warisan_Tahap2.owl` (nama historis dipertahankan); 5.221 RDF triples; 75 SWRL, 75 diterjemahkan; 31 baseline SWRL tidak berubah menurut `tests/test_tahap2.py`.

| Pemeriksaan aktual | Hasil |
|---|---|
| RDF/XML parse (`rdflib.Graph().parse`) | PASS, 5.221 triples |
| ROBOT 1.9.8 `validate-profile --profile DL` pada **sumber lengkap** | PASS, `hasil_uji/audit/TAHAP3_FULL_PROFILE.txt` |
| HermiT pada sumber lengkap dengan SWRL built-in | ERROR: `A SWRL rule uses a built-in atom, but built-in atoms are not supported yet.`; konsistensi **OWL+SWRL tidak terbukti** |
| HermiT pada graf OWL-only sementara (`without_swrl`) | Exit 0; 842 triples sumber sementara, 903 triples hasil inferensi. Ini bukan bukti konsistensi SWRL. |
| Named subclasses dari `owl:Nothing` dalam output OWL-only | 0 teramati; pemeriksaan eksplisit `getUnsatisfiableClasses()` OWLAPI **belum dijalankan**, jadi tidak diklaim lengkap. |
| Jena Generic Rule Reasoner | Tidak sama dengan OWL 2 DL; OWL metadata deklaratif tidak membuktikan keputusan individual. |

Reproduksi: `java -jar %LOCALAPPDATA%/Temp/opencode/robot-1.9.8.jar validate-profile --input HIKMAH_SROIQD_Warisan_Tahap2.owl --profile DL --output hasil_uji/audit/TAHAP3_FULL_PROFILE.txt`; OWL-only dibangkitkan oleh `audit.tahap2_validation.without_swrl` ke direktori temp; jangan memuat versi OWL-only ke Fuseki.
