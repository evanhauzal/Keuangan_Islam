# HIKMAH — laporan implementasi radd jumhur Tahap 5C (13 Desember 2026)

**Profil akademik terbatas; bukan fatwa dan bukan satu-satunya tafsir KHI 193.** Pemilihan `SUNNI_JUMHUR_RADD` wajib eksplisit. Tanpa pilihan dan premis yang lengkap, F05 tetap `NEEDS_EXPERT_REVIEW` tanpa nominal.

## Pengetahuan sebelum/sesudah

Sebelumnya OWL memiliki `RaddLayak`, `PenerimaRaddAnakPerempuan`, `PenerimaRaddIbu`, `TidakAdaAshabahTercakup`, `RaddKHI193TanpaPasangan` (WR15/17/50), dan keputusan generik `RADD`/`RADD_RECIPIENT`. WR50 hanya memfinalkan **KHI tanpa pasangan**; tidak ada pengecualian pasangan sebagai keputusan final terprofil. Memakai `RaddLayak` saja pada F05 tidak sah karena marker itu belum menetapkan tafsir pasangan.

Migrasi idempoten `scripts/extend_tahap5c_radd.py` menambahkan tepat **lima SWRL (99 → 104)**. WR61A mengenali kasus tertutup untuk pasangan *suami atau istri* dan **satu atau lebih** putri, bukan jumlah tertentu. Syarat eksplisit mencakup profil dipilih, roster sinkron, silsilah lengkap, ketiadaan ayah, kakek, putra, seluruh cucu garis putra dan saudara, tidak ada nenek yang layak, serta tidak ada wasiat/harta bersama. WR61B mensyaratkan WR15 `RaddLayak`, WR17 `TidakAdaAshabahTercakup`, dan total bagian awal **lebih kecil dari satu**, sebelum menyimpulkan `RADD` final. Dua aturan WR61C memfinalkan `RADD_EXCLUDED` untuk kelompok pasangan yang mendapat bagian tetap. Penerima pool memakai kelas WR15 yang sudah ada (putri dan ibu bila keduanya mendapat bagian tetap), tidak dibuat ulang. Metadata `profilKeputusanRadd` memisahkan WR50 KHI dan WR61 jumhur.

**Dasar profil:** [Ahkam, *Konsep Radd dalam KHI*](https://ejournal.uinsatu.ac.id/index.php/ahkam/article/view/2824) menguraikan dua pendekatan terhadap pasangan dalam radd; [Islam Futura, *Ahli Waris Penerima Radd Menurut KHI*](https://jurnal.ar-raniry.ac.id/index.php/islamfutura/article/download/334/313) menerangkan jumhur mengecualikan suami/istri sementara pemaknaan KHI 193 berbeda. Rujukan ini adalah dukungan akademik, **bukan** pengesahan yudisial atau persetujuan ahli pada kasus pengguna. Kelayakan kakek, cucu, nenek, saudara, atau komposisi rumit belum digeneralisasi dari sumber tersebut.

## Bukti reasoning nyata

`python -m audit.probe_tahap5c` menjalankan query SPARQL di Jena dan menyimpan hasilnya di [`audit/TAHAP5C_LIVE_SPARQL.json`](audit/TAHAP5C_LIVE_SPARQL.json); sumber query ada di [`audit/probe_tahap5c.py`](../audit/probe_tahap5c.py). Dari kasus F05 dengan profil eksplisit, Jena menghasilkan fakta berikut (prefix `k:` = `http://kbr.quran.expert/ontology#`; `?kasus` = UUID sementara):

```turtle
?kasus a k:BagianIstriSeperdelapan, k:BagianAnakPerempuanTunggal,
         k:KasusRaddJumhurTertutup5C, k:TidakAdaAshabahTercakup,
         k:RaddJumhurFinal5C, k:PenerimaRaddAnakPerempuan,
         k:PasanganIstriTidakMenerimaRadd5C .
k:RaddJumhurFinal5C k:jenisKeputusanHukum "RADD" ;
                     k:statusKeputusan "FINAL" ;
                     k:profilKeputusanRadd "SUNNI_JUMHUR_RADD" .
k:PasanganIstriTidakMenerimaRadd5C k:jenisKeputusanHukum "RADD_EXCLUDED" ;
                       k:idKelompokKeputusan "istri" ; k:statusKeputusan "FINAL" .
k:PenerimaRaddAnakPerempuan k:jenisKeputusanHukum "RADD_RECIPIENT" ;
                               k:idKelompokKeputusan "anak_perempuan" .
```

Sumber bagian awal yang dibaca SPARQL adalah WR01 (QS 4:12: **1/8**) dan WR09 (QS 4:11: **1/2**). Alokasi hasil: istri tetap **1/8 = Rp15.000.000**; putri **7/8 = Rp105.000.000** (tambahan 3/8); total tepat Rp120.000.000. Output menampilkan `bagian_awal`, `bagian_total`, `decisions`, metode `radd`, serta cleanup UUID `true`.

## Uji positif dan kontrol negatif

| Komposisi; harta Rp120 juta | Keputusan |
|---|---|
| Istri + satu putri | Rp15 juta + Rp105 juta (1/8 dan 7/8). |
| Suami + satu putri | Rp30 juta + Rp90 juta (1/4 dan 3/4). |
| Istri + dua putri | Rp15 juta + Rp52,5 juta + Rp52,5 juta; **2/3 awal adalah bagian bersama**. |
| Istri + ibu + putri | Rp15 juta + Rp26,25 juta + Rp78,75 juta: dua penerima radd berbobot **1/6 : 1/2 = 1 : 3**. |
| Suami + ibu + putri | Rp30 juta + Rp22,5 juta + Rp67,5 juta. |

Tanpa profil / KHI F05, tanpa premis jumlah saudara, tanpa verifikasi nenek/silsilah, ketika ada nenek yang belum dimodelkan, ahli waris lain, ahli waris terhalang, ayah (F01/F04), putra ashabah, atau saudara tambahan: **tidak ada keputusan radd final/nominal**. Kasus dengan residu ayah atau putra tidak dipaksa menjadi radd maupun `SUCCESS` pada profil terbatas. Pengujian konflik pool radd vs pengecualian dan radd vs residu mengharuskan error, bukan hasil nominal.

## Validasi dan regresi aktual

| Langkah | Hasil |
|---|---|
| `python scripts/swrl_to_jena.py` | **104/104 PASS**; [`audit/TAHAP5C_TRANSLATOR.txt`](audit/TAHAP5C_TRANSLATOR.txt). Fuseki di-*force recreate* sesudah regenerasi. |
| `python tests/test_reasoning.py` | **31/31 PASS** (live); [`audit/TAHAP5C_REASONING.txt`](audit/TAHAP5C_REASONING.txt). |
| `python -m unittest tests.test_tahap3d tests.test_tahap3e tests.test_tahap4 tests.test_tahap5c -q` | **23/23 PASS** (live), termasuk 5 metode Tahap 5C dengan banyak subkasus. |
| `python -m unittest discover -s tests -p "test_*.py" -q` | **145 metode: 139 OK, 6 FAIL historis, 1 SKIP tingkat `setUpClass`**; [`audit/TAHAP5C_PYTHON.txt`](audit/TAHAP5C_PYTHON.txt). Perintah exit 1: **bukan** suite PASS. Enam kegagalan masih ekspektasi lama KHI F01/F04/F05 dan turunannya; tidak ada kegagalan baru. |
| `python -m pytest tests/e2e -q` (browser Edge, server 8766) | **35 PASS, 0 FAIL, 0 SKIP** termasuk skenario F05 jumhur desktop/mobile dan F05 KHI tetap review. [`audit/TAHAP5C_ALL_BROWSER.txt`](audit/TAHAP5C_ALL_BROWSER.txt), screenshot `hasil_uji/browser/screenshots/test_jumhur_f05_browser.png` / `test_jumhur_f05_mobile_browser.png`. |
| ROBOT 1.9.11 `validate-profile --profile DL` | **PASS:** [`audit/TAHAP5C_FULL_PROFILE.txt`](audit/TAHAP5C_FULL_PROFILE.txt). |
| HermiT dengan semua SWRL dikecualikan | **OWL-only konsisten**, `EXCLUDED_SWRL=104`, `UNSATISFIABLE_NAMED_CLASSES=0`; [`audit/TAHAP5C_OWL_ONLY.txt`](audit/TAHAP5C_OWL_ONLY.txt). **Tidak membuktikan konsistensi OWL+SWRL.** |

**Batas yang disengaja:** profil baru hanya memfinalkan kasus tertutup dengan pasangan + putri dan paling jauh ibu; belum mengesahkan radd pada seluruh daftar ashabul furudh nasabiyah, semua keadaan saudara/nenek/cucu, atau no-spouse di luar pola KHI yang sudah ada. Profil jumhur untuk kasus yang tidak memenuhi marker WR61A tetap review; ini bukan kebijakan umum untuk setiap keluarga. Python tetap mempunyai validasi teknis dan interpreter generik, **tidak** memilih pasangan atau penerima radd berdasarkan `hubungan`. Kebijakan fikih yang berbeda harus tetap dipilih dan diaudit tersendiri.
