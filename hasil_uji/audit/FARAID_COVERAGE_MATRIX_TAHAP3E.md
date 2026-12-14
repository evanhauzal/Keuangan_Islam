# Matriks cakupan warisan Tahap 3E — bukan fatwa

Legenda: **FINAL TERBATAS** = inferensi hak final per ID + seluruh bagian berjumlah tepat satu + fakta keluarga/kelayakan nenek lengkap, tanpa ahli waris relevan lain. **KANDIDAT** = ada klasifikasi Jena tetapi belum hak final. Bukti live: `tests/test_tahap3e.py`, `hasil_uji/audit/TAHAP3E_LIVE_SPARQL.json`; referensi [KHI 181–182](https://bphn.go.id/data/documents/perkawinan.pdf), [Tirmidzi 2027](https://hadits.tazkia.ac.id/hadits/bab/3:1387).

| Kerabat/kombinasi | Aturan dan status | Nominal Rp120 / batas |
|---|---|---|
| **2 saudara seibu (lelaki/perempuan) + 1 saudari kandung + 1 nenek ibu** | WR28 + WR29 + WR44 → WR53 marker dan WR54/55/56 final; KHI 181–182, Tirmidzi 2027. | **FINAL TERBATAS**, seibu Rp20+20, kandung Rp60, nenek Rp20. |
| Komposisi sama, **1 nenek ayah** | WR44 nenek ayah; ayah/ibu/kakek tidak hidup, seluruh penghalang lain nol. | **FINAL TERBATAS**, Rp20+20+60+20. Tidak digeneralisasi pada ayah hidup. |
| Komposisi sama, **2 nenek ibu+ayah** | WR51A/B kolektif; WR53 mensyaratkan **kedua** class kandidat dan count layak 2. | **FINAL TERBATAS**, Rp20+20+60+10+10; nenek berbagi 1/6, seibu berbagi 1/3. |
| 2 seibu + 1 kandung **tanpa nenek** | WR28/29, tetapi tidak ada marker WR53; awal 1/3+1/2=5/6. | **KANDIDAT/REVIEW**, tidak menerapkan radd KHI 193 secara spekulatif. |
| Saudara seibu tunggal / kolektif lain | WR27/28, penghalangan WR20–24. | **KANDIDAT**, tidak otomatis nominal 1/6/1/3. |
| Saudari kandung tunggal / kolektif lain, ashabah laki-laki, ma'al/bil ghair | WR29–31/36/38. | **KANDIDAT**, kecuali satu saudari di komposisi final di atas. Tidak memaksakan residu. |
| Saudara seayah perempuan tunggal/kolektif, seayah lelaki ashabah/ma'al ghair | WR25, WR32–38; WR33 dua saudari = **2/3 kolektif kandidat**. | **KANDIDAT**; prioritas kandung, cucu, kakek dan residu belum disahkan pada kombinasi lain. |
| Nenek ibu atau ayah tunggal / dua nenek dalam kombinasi lain | WR23/44/51A/B. | **KANDIDAT**, tidak memberi 1/6 otomatis atau menggandakan 1/6; ibu hidup memblokir. |
| Ayah/ibu/anak/cucu/kakek serta keluarga inti sebelumnya | WR01–17, WR39–50/52; status final tetap terbatas sesuai cakupan 3D. | Tidak diperluas di 3E; F01/F04/F05 tetap **REVIEW**. |
| Paman, keponakan, kerabat jauh | Tidak dihitung; flag `ada_ahli_waris_lain=true` menolak final. | **OUT_OF_SCOPE**; keberadaan tidak disembunyikan. |

Semua hasil final 3E mensyaratkan boolean/count negatif **eksplisit** untuk anak/cucu garis putra, pasangan, ayah/ibu/kakek, saudara lelaki kandung dan semua saudara seayah; `faktaSilsilahLengkap`, `kondisiNenekSudahDiverifikasi`, daftar individu terverifikasi tanpa penghalang, serta tidak ada wasiat/harta bersama, sengketa, atau kerabat luar cakupan. Orang yang tercatat tetapi belum memenuhi syarat **tidak** dipaksa masuk final. Cucu garis putri tercatat atau kerabat tambahan dalam daftar menahan final via pemeriksaan semua anggota. Keterbatasan pencatatan kerabat yang sama sekali tidak dilaporkan tetap perlu mitigasi pengguna/ahli.
