# Pemeriksaan ontologi Tahap 3D

Ontologi aktif `HIKMAH_SROIQD_Warisan_Tahap2.owl` (nama historis); backup 3D di `audit/backups/HIKMAH_SROIQD_Warisan_Tahap3D-baseline.owl` dan `audit/backups/HIKMAH_SROIQD_Warisan_Tahap3D-before-parent-guard.owl`. **5.635 RDF triples, 81 SWRL**: 80 3C tetap, WR52 baru **review-only** KHI 185 garis putri. RDF kelas `KasusPenggantiKHI185PerluReview` memiliki metadata `dasarHukumKHI=KHI 185`, `rujukanKebijakan`, `statusValidasiKebijakan=NEEDS_EXPERT_REVIEW`; tidak ada pecahan atau class hak final. Nilai input `kebijakanPasal185Dipilih` / `kebijakanKlasikDipilih` bertipe `xsd:boolean`; parent edge `melaluiAnakTercatat`, parent `hidupSaatPewarisWafat=false` dan generasi `xsd:integer` diuji live. Body WR52 menggunakan tiga variabel terikat melalui premis kasus, cucu, orang tua; head hanya variabel kasus yang muncul dalam body. Rule keluarga lama dan konstruksi SROIQ(D) tidak dihapus.

| Perintah / alat dijalankan | Hasil dan batas |
|---|---|
| `python scripts/swrl_to_jena.py` (mem-parse RDF/XML) | **81/81 aturan berhasil, 0 gagal**, 5.635 triples; Fuseki di-*recreate* setelah regenerasi Jena. |
| `java -jar %LOCALAPPDATA%/Temp/opencode/robot-1.9.8.jar validate-profile --input HIKMAH_SROIQD_Warisan_Tahap2.owl --profile DL --output hasil_uji/audit/TAHAP3D_FULL_PROFILE.txt` | **PASS**: `Ontology and imports closure in profile`. Bukan bukti konsistensi SWRL. |
| `java --class-path %LOCALAPPDATA%/Temp/opencode/robot-1.9.8.jar audit/Tahap3COwlOnlyCheck.java HIKMAH_SROIQD_Warisan_Tahap2.owl` | HermiT setelah **81 SWRL dieksklusi hanya dalam memori**: `OWL_ONLY_CONSISTENT=true`; `getUnsatisfiableClasses().getEntitiesMinusBottom()` = **0**. |
| `python tests/test_reasoning.py`; `python -m unittest tests.test_tahap3d -v` | **31/31** reasoning live; **5/5** live 3D termasuk WR52 KHI vs klasik, ibu hidup/nasab/ID salah, API review tanpa nominal, tiga kasus review, nominal 120 & 720; runtime Jena tidak sama dengan konsistensi DL penuh. |
| `tests.test_warisan.IntegrationLanjutan.test_conflicting_adjustments_and_cleanup` dan `tests.test_tahap2.StaticTahap2.test_inference_conflict_prevents_nominal` | Uji konflik Aul+Radd/snapshot (live) dan kandidat terhalang yang saling bertentangan (unit layanan simulasi), gagal tertutup. Tidak mengklaim generalisasi semua konflik ontologi. |

HermiT sebelumnya menolak SWRL built-ins. **OWL+SWRL secara keseluruhan tidak terbukti konsisten/complete**; hasil OWL-only dan Jena Generic Rule Reasoner tidak menggantikannya. Pemilihan KHI 185 bukan pengesahan ahli; status review tertulis pada kelas.
