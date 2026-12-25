'use strict';
(() => {
  const root = document.getElementById('warisan-app');
  if (!root) return;

  const RELATIONS = [
    { group: 'Keluarga Inti', value: 'istri', label: 'Istri', gender: 'perempuan', max: 4, category: 'spouse' },
    { group: 'Keluarga Inti', value: 'suami', label: 'Suami', gender: 'laki_laki', max: 1, category: 'spouse' },
    { group: 'Keluarga Inti', value: 'anak_laki_laki', label: 'Anak laki-laki', gender: 'laki_laki', max: null, category: 'children' },
    { group: 'Keluarga Inti', value: 'anak_perempuan', label: 'Anak perempuan', gender: 'perempuan', max: null, category: 'children' },
    { group: 'Keluarga Inti', value: 'ayah', label: 'Ayah', gender: 'laki_laki', max: 1, category: 'parent_father' },
    { group: 'Keluarga Inti', value: 'ibu', label: 'Ibu', gender: 'perempuan', max: 1, category: 'parent_mother' },
    { group: 'Cucu (Generasi ke-2)', value: 'cucu_laki_laki_garis_putra', label: 'Cucu laki-laki (dari anak laki-laki)', gender: 'laki_laki', max: null, category: 'paternal_gc', parentRelation: 'anak_laki_laki' },
    { group: 'Cucu (Generasi ke-2)', value: 'cucu_perempuan_garis_putra', label: 'Cucu perempuan (dari anak laki-laki)', gender: 'perempuan', max: null, category: 'paternal_gc', parentRelation: 'anak_laki_laki' },
    { group: 'Cucu (Generasi ke-2)', value: 'cucu_laki_laki_garis_putri', label: 'Cucu laki-laki (dari anak perempuan)', gender: 'laki_laki', max: null, category: 'maternal_gc', parentRelation: 'anak_perempuan' },
    { group: 'Cucu (Generasi ke-2)', value: 'cucu_perempuan_garis_putri', label: 'Cucu perempuan (dari anak perempuan)', gender: 'perempuan', max: null, category: 'maternal_gc', parentRelation: 'anak_perempuan' },
    { group: 'Saudara Pewaris', value: 'saudara_kandung_laki_laki', label: 'Saudara kandung laki-laki', gender: 'laki_laki', max: null, category: 'full_siblings' },
    { group: 'Saudara Pewaris', value: 'saudara_kandung_perempuan', label: 'Saudara kandung perempuan', gender: 'perempuan', max: null, category: 'full_siblings' },
    { group: 'Saudara Pewaris', value: 'saudara_seayah_laki_laki', label: 'Saudara seayah laki-laki', gender: 'laki_laki', max: null, category: 'paternal_siblings' },
    { group: 'Saudara Pewaris', value: 'saudara_seayah_perempuan', label: 'Saudara seayah perempuan', gender: 'perempuan', max: null, category: 'paternal_siblings' },
    { group: 'Saudara Pewaris', value: 'saudara_seibu_laki_laki', label: 'Saudara seibu laki-laki', gender: 'laki_laki', max: null, category: 'maternal_siblings' },
    { group: 'Saudara Pewaris', value: 'saudara_seibu_perempuan', label: 'Saudara seibu perempuan', gender: 'perempuan', max: null, category: 'maternal_siblings' },
    { group: 'Kakek dan Nenek', value: 'kakek_dari_ayah', label: 'Kakek (dari garis ayah)', gender: 'laki_laki', max: 1, category: 'grandfather' },
    { group: 'Kakek dan Nenek', value: 'nenek_dari_ayah', label: 'Nenek (dari garis ayah)', gender: 'perempuan', max: 1, category: 'grandmothers' },
    { group: 'Kakek dan Nenek', value: 'nenek_dari_ibu', label: 'Nenek (dari garis ibu)', gender: 'perempuan', max: 1, category: 'grandmothers' },
    { group: 'Lainnya (KHI)', value: 'ahli_waris_pengganti_khi', label: 'Ahli waris pengganti (KHI)', gender: null, max: null, category: 'substitute' },
  ];
  const REL_MAP = Object.fromEntries(RELATIONS.map(r => [r.value, r]));

  const ASSET_TYPES = [
    ['barang', 'Barang (Rumah, Mobil, Properti)'],
    ['uang', 'Uang Tunai / Tabungan'],
    ['emas', 'Emas'],
    ['piutang', 'Piutang'],
  ];

  const POLICIES = [
    ['KHI_REVIEW', 'Kompilasi Hukum Islam (KHI) — Kasus yang Tercakup', 'Menghitung nominal untuk susunan yang memiliki kebijakan aplikasi dan aturan KB lengkap; hasilnya bukan putusan pengadilan atas perkara nyata.'],
    ['KHI_PASAL185_REVIEW', 'KHI Pasal 185 (Ahli Waris Pengganti) — Mode Pemeriksaan Ahli', 'Mode pemeriksaan ahli untuk jalur cucu/pengganti; belum menghasilkan nominal pembagian final.'],
    ['SUNNI_KLASIK_REVIEW', 'Fikih Sunni Klasik — Mode Pemeriksaan Ahli', 'Mode pemeriksaan ahli untuk perbandingan mazhab; belum menghasilkan nominal pembagian final.'],
    ['SUNNI_JUMHUR_RADD', 'Radd Jumhur — Pengecualian Pasangan (Cakupan Terbatas)', 'Profil akademik eksplisit untuk radd: pasangan menerima bagian tetap, tambahan sisa hanya bagi penerima nasab yang diputus KB; komposisi lain tetap perlu review.'],
  ];

  const CATEGORY_GROUPS = [
    {
      key: 'spouse',
      label: 'Pasangan pewaris (istri / suami)',
      fields: [
        ['jumlahIstri', 'Jumlah istri hidup & terverifikasi', ['istri']],
        ['jumlahSuami', 'Jumlah suami hidup & terverifikasi', ['suami']],
      ],
    },
    {
      key: 'children',
      label: 'Anak kandung pewaris',
      fields: [
        ['jumlahAnak', 'Total anak hidup & terverifikasi', ['anak_laki_laki', 'anak_perempuan']],
        ['jumlahAnakLakiLaki', 'Anak laki-laki', ['anak_laki_laki']],
        ['jumlahAnakPerempuan', 'Anak perempuan', ['anak_perempuan']],
      ],
    },
    {
      key: 'paternal_gc',
      label: 'Cucu dari garis anak laki-laki',
      fields: [
        ['jumlahCucuLakiLakiGarisPutra', 'Cucu laki-laki (garis putra)', ['cucu_laki_laki_garis_putra']],
        ['jumlahCucuPerempuanGarisPutra', 'Cucu perempuan (garis putra)', ['cucu_perempuan_garis_putra']],
      ],
    },
    {
      key: 'full_siblings',
      label: 'Saudara kandung',
      fields: [
        ['jumlahSaudaraKandungLakiLaki', 'Saudara kandung laki-laki', ['saudara_kandung_laki_laki']],
        ['jumlahSaudaraKandungPerempuan', 'Saudara kandung perempuan', ['saudara_kandung_perempuan']],
      ],
    },
    {
      key: 'paternal_siblings',
      label: 'Saudara seayah',
      fields: [
        ['jumlahSaudaraSeayahLakiLaki', 'Saudara seayah laki-laki', ['saudara_seayah_laki_laki']],
        ['jumlahSaudaraSeayahPerempuan', 'Saudara seayah perempuan', ['saudara_seayah_perempuan']],
      ],
    },
    {
      key: 'maternal_siblings',
      label: 'Saudara seibu',
      fields: [
        ['jumlahSaudaraSeibuTotal', 'Total saudara seibu', ['saudara_seibu_laki_laki', 'saudara_seibu_perempuan']],
      ],
    },
    {
      key: 'grandmothers',
      label: 'Nenek yang memenuhi syarat',
      isGrandmother: true,
      fields: [
        ['jumlahNenekPenerimaLayak', 'Jumlah nenek penerima layak', ['nenek_dari_ayah', 'nenek_dari_ibu']],
      ],
    },
  ];

  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const money = v => v == null ? 'Belum dapat ditentukan' : `Rp ${String(v).replace(/\B(?=(\d{3})+(?!\d))/g, '.')}`;
  const parseIntStrict = raw => {
    const clean = String(raw ?? '').trim().replace(/\./g, '');
    if (!/^\d+$/.test(clean)) return null;
    const n = Number(clean);
    return Number.isSafeInteger(n) ? n : null;
  };
  const fmtPreview = raw => {
    const n = parseIntStrict(raw);
    return n === null ? '' : money(n);
  };

  let assetMode = 'detailed';
  let simpleTotal = '';
  let assets = [{ nama: '', jenis: 'barang', nilai_rupiah: '' }];
  let debts = [];
  let heirs = [];
  let nextHeirSeq = 1;
  let consultationVersion = 0;
  let lastConsultation = null; // { payload, result, assetMode }

  const categoryVerificationState = Object.fromEntries(CATEGORY_GROUPS.map(g => [g.key, { mode: '', manual: {}, stale: false }]));

  const buildRelationOptions = () => {
    const groups = [];
    for (const r of RELATIONS) {
      let grp = groups.find(g => g.name === r.group);
      if (!grp) { grp = { name: r.group, items: [] }; groups.push(grp); }
      grp.items.push(r);
    }
    return groups.map(g => `<optgroup label="${esc(g.name)}">${g.items.map(r => `<option value="${esc(r.value)}">${esc(r.label)}</option>`).join('')}</optgroup>`).join('');
  };

  const threeStateOptions = (yesLabel = 'Ya', noLabel = 'Tidak') =>
    `<option value="">Belum diketahui</option><option value="true">${esc(yesLabel)}</option><option value="false">${esc(noLabel)}</option>`;

  root.innerHTML = `
  <div class="layout">
    <div>
      <form id="warisan-form" novalidate>
        <section class="panel" id="section-estate">
          <div class="actions">
            <button type="button" class="secondary" id="demo-case">Muat Contoh Kasus</button>
            <button type="button" class="danger" id="reset-form">Reset Formulir</button>
          </div>
          <p class="muted" id="demo-notice">Isi fakta nyata yang telah diverifikasi, atau muat contoh sintetis untuk mencoba alur dan distribusi aset.</p>

          <span class="step-tag">Bagian 1</span>
          <h2>Data Pewaris &amp; Harta</h2>
          <div class="grid">
            <label>Jenis kelamin pewaris
              <select name="jenis_kelamin_pewaris" id="jenis_kelamin_pewaris">
                <option value="">Pilih jenis kelamin</option>
                <option value="laki_laki">Laki-laki</option>
                <option value="perempuan">Perempuan</option>
              </select>
              <span class="field-error" id="err-jenis_kelamin_pewaris"></span>
            </label>
            <label>Tanggal perhitungan (opsional)
              <input type="date" name="tanggal_perhitungan" id="tanggal_perhitungan">
              <span class="muted">Catatan kasus; tidak memengaruhi aturan faraid.</span>
            </label>
          </div>

          <h3>Sumber Nilai Harta Pewaris</h3>
          <div class="mode-switch" role="radiogroup" aria-label="Sumber nilai harta">
            <label class="mode-option active" id="mode-opt-detailed">
              <input type="radio" name="asset_mode" value="detailed" checked>
              <span><b>Rincian aset</b><br><span class="muted">Mendukung daftar barang (rumah, mobil, emas, uang) dan alokasi CSP.</span></span>
            </label>
            <label class="mode-option" id="mode-opt-simple">
              <input type="radio" name="asset_mode" value="simple">
              <span><b>Total harta sederhana</b><br><span class="muted">Satu angka total harta terverifikasi, tanpa pembagian barang CSP.</span></span>
            </label>
          </div>

          <div id="detailed-assets-box">
            <div class="chips" aria-label="Tambah aset cepat">
              <button type="button" class="chip" data-preset="Rumah" data-jenis="barang">+ Rumah</button>
              <button type="button" class="chip" data-preset="Mobil" data-jenis="barang">+ Mobil</button>
              <button type="button" class="chip" data-preset="Uang tunai" data-jenis="uang">+ Uang</button>
              <button type="button" class="chip" data-preset="Emas" data-jenis="emas">+ Emas</button>
              <button type="button" class="chip" data-preset="Piutang" data-jenis="piutang">+ Piutang</button>
            </div>
            <div id="assets-list"></div>
            <span class="field-error" id="err-assets"></span>
            <div class="actions">
              <button type="button" class="secondary" id="add-asset">+ Tambah Aset</button>
            </div>
          </div>

          <div id="simple-asset-box" class="hidden">
            <label>Total nilai harta pewaris terverifikasi (Rp)
              <input type="text" inputmode="numeric" name="total_harta_sederhana" id="total_harta_sederhana" placeholder="Contoh: 120000000">
              <span class="money-preview" id="preview-simple-total"></span>
              <span class="field-error" id="err-simple-total"></span>
            </label>
            <p class="muted">Mode sederhana menonaktifkan rincian aset fisik dan pembagian barang CSP agar harta tidak terhitung dua kali.</p>
          </div>

          <h3>Utang, Biaya &amp; Kewajiban</h3>
          <div id="debts-list"></div>
          <span class="field-error" id="err-debts"></span>
          <div class="actions">
            <button type="button" class="secondary" id="add-debt">+ Tambah Utang</button>
          </div>

          <div class="grid">
            <label>Biaya pengurusan jenazah (Rp)
              <input type="text" inputmode="numeric" name="biaya_jenazah" id="biaya_jenazah" placeholder="Isi 0 jika tidak ada">
              <span class="money-preview" id="preview-biaya"></span>
              <span class="field-error" id="err-biaya_jenazah"></span>
            </label>
            <label>Wasiat / kewajiban sah lain terverifikasi (Rp)
              <input type="text" inputmode="numeric" name="kewajiban_lain_terverifikasi" id="kewajiban_lain_terverifikasi" placeholder="Isi 0 jika tidak ada">
              <span class="money-preview" id="preview-kewajiban"></span>
              <span class="field-error" id="err-kewajiban_lain_terverifikasi"></span>
            </label>
          </div>

          <div class="grid">
            <label>Apakah aset sudah dipisahkan dari harta bersama dan diverifikasi milik pewaris?
              <select name="aset_milik_pewaris_terverifikasi" id="aset_milik_pewaris_terverifikasi">
                ${threeStateOptions('Ya, sudah diverifikasi', 'Belum / tidak terverifikasi')}
              </select>
              <span class="field-error" id="err-aset_milik_pewaris_terverifikasi"></span>
            </label>
            <label>Apakah terdapat harta bersama (gono-gini) yang belum dipisahkan?
              <select name="adaHartaBersama" id="adaHartaBersama">
                ${threeStateOptions('Ya, ada harta bersama', 'Tidak ada')}
              </select>
            </label>
            <label>Apakah terdapat wasiat terverifikasi yang belum diselesaikan?
              <select name="adaWasiatTerverifikasi" id="adaWasiatTerverifikasi">
                ${threeStateOptions('Ya, ada wasiat', 'Tidak ada')}
              </select>
            </label>
            <label>Apakah seluruh utang dan kewajiban terkait harta sudah diperiksa?
              <select name="kewajiban_diperiksa" id="kewajiban_diperiksa">
                ${threeStateOptions('Ya, sudah diperiksa', 'Belum diperiksa')}
              </select>
              <span class="field-error" id="err-kewajiban_diperiksa"></span>
            </label>
          </div>

          <div class="summary-box" id="estate-summary" aria-live="polite"></div>
        </section>

        <section class="panel" id="section-heirs">
          <span class="step-tag">Bagian 2 &amp; 3</span>
          <h2>Daftar Ahli Waris &amp; Detail Individual</h2>
          <p class="muted">Tambahkan kerabat secara langsung. ID unik dibuat otomatis dan stabil (p1, p2, …). Buka detail tiap orang bila perlu mencatat nasab cucu atau kondisi khusus.</p>
          <div class="quick-bar">
            <label>Hubungan keluarga
              <select id="quick-relation">${buildRelationOptions()}</select>
            </label>
            <label>Jumlah orang
              <input type="number" id="quick-count" min="1" max="50" value="1">
            </label>
            <button type="button" id="add-heirs-btn">+ Tambahkan</button>
          </div>
          <span class="field-error" id="err-heirs"></span>
          <div id="heirs-list"></div>
        </section>

        <section class="panel" id="section-verification">
          <span class="step-tag">Bagian 4</span>
          <h2>Verifikasi Kelengkapan Keluarga</h2>
          <p class="muted">Sistem ini tidak menganggap data kosong sebagai “tidak ada” atau “0”. Jawab setiap pertanyaan secara eksplisit sesuai fakta yang benar-benar diketahui.</p>

          <div class="grid">
            <label>Apakah daftar anggota keluarga yang diketahui sudah lengkap?
              <select name="faktaSilsilahLengkap" id="faktaSilsilahLengkap">
                ${threeStateOptions('Ya, daftar sudah lengkap', 'Belum lengkap')}
              </select>
            </label>
            <label>Apakah ada ahli waris lain di luar daftar di atas (mis. paman, bibi, keponakan)?
              <select name="ada_ahli_waris_lain" id="ada_ahli_waris_lain">
                ${threeStateOptions('Ya, ada ahli waris lain di luar daftar', 'Tidak ada (semua sudah di daftar)')}
              </select>
            </label>
            <label>Apakah terdapat sengketa keluarga atau kondisi khusus?
              <select name="ada_sengketa_atau_kondisi_khusus" id="ada_sengketa_atau_kondisi_khusus">
                ${threeStateOptions('Ya, ada sengketa/kondisi khusus', 'Tidak ada')}
              </select>
            </label>
            <label>Apakah ayah pewaris masih hidup saat pewaris meninggal?
              <select name="ayahHidup" id="ayahHidup">
                ${threeStateOptions('Ya, masih hidup', 'Tidak (sudah wafat)')}
              </select>
            </label>
            <label>Apakah ibu pewaris masih hidup saat pewaris meninggal?
              <select name="ibuHidup" id="ibuHidup">
                ${threeStateOptions('Ya, masih hidup', 'Tidak (sudah wafat)')}
              </select>
            </label>
            <label>Apakah kakek dari garis ayah masih hidup saat pewaris meninggal?
              <select name="kakekDariAyahHidup" id="kakekDariAyahHidup">
                ${threeStateOptions('Ya, masih hidup', 'Tidak / tidak ada')}
              </select>
            </label>
          </div>

          <h3>Verifikasi Per Kategori Kerabat</h3>
          <p class="muted">Setiap kategori perlu dikonfirmasi terpisah. Mengubah daftar ahli waris akan mengatur ulang verifikasi kategori terkait menjadi “Belum diketahui”.</p>
          <div id="category-verifications" class="grid"></div>

          <details id="extra-verification-details">
            <summary>Verifikasi tambahan kakek &amp; generasi cucu (opsional)</summary>
            <div class="grid">
              <label>Apakah kondisi kakek sudah diverifikasi menyeluruh?
                <select name="kondisiKakekSudahDiverifikasi" id="kondisiKakekSudahDiverifikasi">
                  ${threeStateOptions('Ya, sudah diverifikasi', 'Belum / tidak')}
                </select>
              </label>
              <label>Apakah generasi cucu sudah diverifikasi?
                <select name="kondisiGenerasiCucuTerverifikasi" id="kondisiGenerasiCucuTerverifikasi">
                  ${threeStateOptions('Ya, sudah diverifikasi', 'Belum / tidak')}
                </select>
              </label>
            </div>
          </details>
        </section>

        <section class="panel" id="section-policy">
          <span class="step-tag">Bagian 5</span>
          <h2>Kebijakan Pemeriksaan</h2>
          <label>Pilih kebijakan pemeriksaan hukum
            <select name="kebijakan_hukum" id="kebijakan_hukum">
              ${POLICIES.map(([v, t]) => `<option value="${v}">${esc(t)}</option>`).join('')}
            </select>
          </label>
          <p class="muted" id="policy-note"></p>
        </section>

        <div class="actions">
          <button type="submit" id="submit-warisan">Hitung Pembagian Warisan →</button>
        </div>
      </form>
    </div>

    <aside>
      <div class="panel result">
        <span class="eyebrow">BAGIAN 6 · HASIL KONSULTASI</span>
        <div id="result" aria-live="polite">
          <h2>Hasil Anda muncul di sini</h2>
          <p class="muted">Lengkapi data harta, daftar ahli waris, dan verifikasi keluarga, lalu klik Hitung Pembagian Warisan. Tidak ada data yang disimpan.</p>
        </div>
      </div>
      <div id="csp" aria-live="polite"></div>
    </aside>
  </div>`;

  const form = root.querySelector('#warisan-form');
  const $ = s => root.querySelector(s);
  const elResult = $('#result');
  const elCsp = $('#csp');

  function invalidateConsultation() {
    consultationVersion++;
    lastConsultation = null;
    elCsp.replaceChildren();
    elResult.innerHTML = '<h2>Hasil Anda muncul di sini</h2><p class="muted">Data berubah. Jalankan Hitung Pembagian Warisan untuk hasil terbaru.</p>';
    return consultationVersion;
  }

  function clearFieldErrors() {
    root.querySelectorAll('.field-error').forEach(el => { el.textContent = ''; });
    root.querySelectorAll('[aria-invalid="true"]').forEach(el => el.removeAttribute('aria-invalid'));
  }

  function setError(targetId, msg, inputEl) {
    const err = root.querySelector('#' + targetId);
    if (err) err.textContent = msg;
    if (inputEl) inputEl.setAttribute('aria-invalid', 'true');
  }

  function activeHeirs() {
    return heirs.filter(h => h.hidup_saat_pewaris_wafat && h.hubungan_keluarga_terverifikasi && !h.penghalang_waris);
  }

  function activeCountsByRelation(rels) {
    return activeHeirs().filter(h => rels.includes(h.hubungan)).length;
  }

  function markCategoryStale(categoryKey) {
    const st = categoryVerificationState[categoryKey];
    if (!st) return;
    if (st.mode === 'verified') {
      st.mode = '';
      st.stale = true;
    }
  }

  function updateEstateSummary() {
    let totalAssets = 0;
    let validAssets = true;
    if (assetMode === 'simple') {
      const n = parseIntStrict(simpleTotal);
      if (n === null) validAssets = false;
      else totalAssets = n;
    } else {
      for (const a of assets) {
        const n = parseIntStrict(a.nilai_rupiah);
        if (n === null) validAssets = false;
        else totalAssets += n;
      }
    }
    let totalDebts = 0;
    let validDebts = true;
    for (const d of debts) {
      const n = parseIntStrict(d.nominal);
      if (n === null) validDebts = false;
      else totalDebts += n;
    }
    const funeral = parseIntStrict($('#biaya_jenazah').value);
    const other = parseIntStrict($('#kewajiban_lain_terverifikasi').value);
    const obligations = totalDebts + (funeral ?? 0) + (other ?? 0);
    const net = Math.max(0, totalAssets - obligations);
    const deficit = Math.max(0, obligations - totalAssets);
    $('#preview-simple-total').textContent = fmtPreview(simpleTotal);
    $('#preview-biaya').textContent = fmtPreview($('#biaya_jenazah').value);
    $('#preview-kewajiban').textContent = fmtPreview($('#kewajiban_lain_terverifikasi').value);
    $('#estate-summary').innerHTML = `
      <div class="summary-row"><span>Total Harta (${assetMode === 'simple' ? 'Total Sederhana' : assets.length + ' aset'})</span><span>${validAssets ? money(totalAssets) : 'Belum lengkap'}</span></div>
      <div class="summary-row"><span>Total Utang (${debts.length} item)</span><span>${validDebts ? money(totalDebts) : 'Belum lengkap'}</span></div>
      <div class="summary-row"><span>Biaya Jenazah + Kewajiban Lain</span><span>${money((funeral ?? 0) + (other ?? 0))}</span></div>
      <div class="summary-row total"><span>Perkiraan Harta Bersih</span><span>${validAssets && validDebts ? money(net) : 'Menunggu angka valid'}</span></div>
      ${deficit > 0 ? `<p class="field-error">Catatan: total kewajiban melebihi harta sebesar ${money(deficit)}.</p>` : ''}
    `;
  }

  function renderAssets() {
    const box = $('#assets-list');
    box.innerHTML = assets.map((a, idx) => `
      <div class="row asset-row" data-idx="${idx}">
        <div class="grid">
          <label>Nama aset
            <input type="text" name="asset_nama" value="${esc(a.nama)}" placeholder="Contoh: Rumah, Mobil, Tabungan">
          </label>
          <label>Jenis aset
            <select name="asset_jenis">
              ${ASSET_TYPES.map(([val, lbl]) => `<option value="${val}" ${a.jenis === val ? 'selected' : ''}>${esc(lbl)}</option>`).join('')}
            </select>
          </label>
          <label>Nilai rupiah (Rp)
            <input type="text" inputmode="numeric" name="asset_nilai" value="${esc(a.nilai_rupiah)}" placeholder="Contoh: 300000000">
            <span class="money-preview">${fmtPreview(a.nilai_rupiah)}</span>
          </label>
        </div>
        ${assets.length > 1 ? `<button type="button" class="danger remove-asset" data-idx="${idx}">Hapus Aset</button>` : ''}
      </div>
    `).join('');

    box.querySelectorAll('.asset-row').forEach(row => {
      const idx = Number(row.dataset.idx);
      row.querySelector('[name="asset_nama"]').oninput = e => {
        assets[idx].nama = e.target.value;
        invalidateConsultation();
      };
      row.querySelector('[name="asset_jenis"]').onchange = e => {
        assets[idx].jenis = e.target.value;
        invalidateConsultation();
      };
      row.querySelector('[name="asset_nilai"]').oninput = e => {
        assets[idx].nilai_rupiah = e.target.value;
        row.querySelector('.money-preview').textContent = fmtPreview(e.target.value);
        updateEstateSummary();
        invalidateConsultation();
      };
      const rm = row.querySelector('.remove-asset');
      if (rm) {
        rm.onclick = () => {
          assets.splice(idx, 1);
          renderAssets();
          updateEstateSummary();
          invalidateConsultation();
        };
      }
    });
  }

  function renderDebts() {
    const box = $('#debts-list');
    if (!debts.length) {
      box.innerHTML = '<p class="muted">Belum ada utang dicatat. Klik "+ Tambah Utang" bila pewaris memiliki utang yang belum lunas.</p>';
      return;
    }
    box.innerHTML = debts.map((d, idx) => `
      <div class="row debt-row" data-idx="${idx}">
        <div class="grid">
          <label>Nama utang
            <input type="text" name="debt_nama" value="${esc(d.nama)}" placeholder="Contoh: Utang bank">
          </label>
          <label>Nominal utang (Rp)
            <input type="text" inputmode="numeric" name="debt_nominal" value="${esc(d.nominal)}" placeholder="Contoh: 15000000">
            <span class="money-preview">${fmtPreview(d.nominal)}</span>
          </label>
        </div>
        <button type="button" class="danger remove-debt" data-idx="${idx}">Hapus Utang</button>
      </div>
    `).join('');

    box.querySelectorAll('.debt-row').forEach(row => {
      const idx = Number(row.dataset.idx);
      row.querySelector('[name="debt_nama"]').oninput = e => {
        debts[idx].nama = e.target.value;
        invalidateConsultation();
      };
      row.querySelector('[name="debt_nominal"]').oninput = e => {
        debts[idx].nominal = e.target.value;
        row.querySelector('.money-preview').textContent = fmtPreview(e.target.value);
        updateEstateSummary();
        invalidateConsultation();
      };
      row.querySelector('.remove-debt').onclick = () => {
        debts.splice(idx, 1);
        renderDebts();
        updateEstateSummary();
        invalidateConsultation();
      };
    });
  }

  function renderHeirs() {
    const extraDetails = $('#extra-verification-details');
    if (extraDetails && heirs.some(h => h.hubungan.startsWith('cucu_') || h.hubungan === 'kakek_dari_ayah')) {
      extraDetails.open = true;
    }
    const box = $('#heirs-list');
    if (!heirs.length) {
      box.innerHTML = '<p class="muted">Belum ada ahli waris ditambahkan. Pilih hubungan keluarga dan jumlah orang di atas, lalu klik "+ Tambahkan".</p>';
      return;
    }

    box.innerHTML = heirs.map((h, idx) => {
      const spec = REL_MAP[h.hubungan];
      const isGrandchild = h.hubungan.startsWith('cucu_');
      const eligibleParents = isGrandchild ? heirs.filter(p => p.hubungan === spec.parentRelation && p.id !== h.id) : [];
      const selectedParent = isGrandchild ? heirs.find(p => p.id === h.melalui_anak_id) : null;
      const needsParent = isGrandchild && !selectedParent;
      const pills = [
        h.hidup_saat_pewaris_wafat ? '<span class="pill">Hidup</span>' : '<span class="pill warn">Wafat sebelum pewaris</span>',
        h.hubungan_keluarga_terverifikasi ? '<span class="pill">Nasab terverifikasi</span>' : '<span class="pill warn">Belum terverifikasi</span>',
        h.penghalang_waris ? '<span class="pill danger">Ada penghalang pribadi</span>' : '',
        needsParent ? '<span class="pill danger">Perlu pilih orang tua</span>' : '',
      ].filter(Boolean).join('');

      return `
      <div class="heir-card" data-id="${esc(h.id)}" data-idx="${idx}">
        <div class="heir-head">
          <div class="heir-title">
            <strong>${esc(h.id)} — ${esc(spec.label)}</strong>
            <div class="heir-badges">${pills}</div>
          </div>
          <div class="actions" style="margin:0">
            <button type="button" class="secondary toggle-detail" data-idx="${idx}">${h.expanded ? 'Tutup Detail' : 'Detail'}</button>
            <button type="button" class="danger remove-heir" data-idx="${idx}">Hapus</button>
          </div>
        </div>
        <div class="heir-detail ${h.expanded ? '' : 'hidden'}">
          <div class="grid">
            <label>Jenis kelamin
              <select name="heir_gender" ${spec.gender ? 'disabled' : ''}>
                <option value="laki_laki" ${h.jenis_kelamin === 'laki_laki' ? 'selected' : ''}>Laki-laki</option>
                <option value="perempuan" ${h.jenis_kelamin === 'perempuan' ? 'selected' : ''}>Perempuan</option>
              </select>
            </label>
            <label>Masih hidup saat pewaris meninggal?
              <select name="heir_living">
                <option value="true" ${h.hidup_saat_pewaris_wafat ? 'selected' : ''}>Ya, masih hidup</option>
                <option value="false" ${!h.hidup_saat_pewaris_wafat ? 'selected' : ''}>Tidak (wafat lebih dulu)</option>
              </select>
            </label>
            <label>Hubungan keluarga sudah diverifikasi?
              <select name="heir_verified">
                <option value="true" ${h.hubungan_keluarga_terverifikasi ? 'selected' : ''}>Ya, terverifikasi</option>
                <option value="false" ${!h.hubungan_keluarga_terverifikasi ? 'selected' : ''}>Belum terverifikasi</option>
              </select>
            </label>
            <label>Memiliki penghalang waris pribadi?
              <select name="heir_blocked">
                <option value="false" ${!h.penghalang_waris ? 'selected' : ''}>Tidak ada</option>
                <option value="true" ${h.penghalang_waris ? 'selected' : ''}>Ya (ada penghalang)</option>
              </select>
            </label>
            ${isGrandchild ? `
              <label>Anak dari siapa cucu ini? (Orang tua penghubung)
                <select name="heir_parent">
                  <option value="">Pilih anak pewaris (${spec.parentRelation === 'anak_laki_laki' ? 'Anak laki-laki' : 'Anak perempuan'})</option>
                  ${eligibleParents.map(p => `<option value="${esc(p.id)}" ${h.melalui_anak_id === p.id ? 'selected' : ''}>${esc(p.id)} — ${esc(REL_MAP[p.hubungan].label)} (${p.hidup_saat_pewaris_wafat ? 'Hidup' : 'Wafat sebelum pewaris'})</option>`).join('')}
                </select>
                <span class="muted">${selectedParent ? `Status orang tua (${esc(selectedParent.id)}): ${selectedParent.hidup_saat_pewaris_wafat ? 'Hidup saat pewaris wafat' : 'Wafat sebelum pewaris'}` : (eligibleParents.length ? 'Pilih salah satu anak pewaris di daftar.' : `Tambahkan terlebih dahulu "${spec.parentRelation === 'anak_laki_laki' ? 'Anak laki-laki' : 'Anak perempuan'}" di Bagian 2.`)}</span>
              </label>
              <label>Generasi keturunan
                <input type="text" value="Generasi ke-2 (cucu langsung)" disabled>
              </label>
            ` : ''}
          </div>
          ${h.hubungan.startsWith('saudara_') ? '<p class="muted">Jenis saudara (kandung/seayah/seibu) dan jenis kelaminnya memengaruhi hak dan penghalangan waris.</p>' : ''}
          ${(h.hubungan === 'kakek_dari_ayah' || h.hubungan.startsWith('nenek_')) ? '<p class="muted">Pastikan status hidup ayah/ibu serta verifikasi kakek/nenek di Bagian 4 sudah diisi.</p>' : ''}
        </div>
      </div>`;
    }).join('');

    box.querySelectorAll('.heir-card').forEach(card => {
      const idx = Number(card.dataset.idx);
      const heir = heirs[idx];
      const spec = REL_MAP[heir.hubungan];

      card.querySelector('.toggle-detail').onclick = () => {
        heir.expanded = !heir.expanded;
        renderHeirs();
      };

      card.querySelector('.remove-heir').onclick = () => {
        const dependents = heirs.filter(other => other.melalui_anak_id === heir.id);
        if (dependents.length && !window.confirm(`${heir.id} menjadi orang tua penghubung untuk ${dependents.map(d => d.id).join(', ')}. Hapus tetap dilakukan?`)) {
          return;
        }
        heirs.splice(idx, 1);
        for (const other of heirs) {
          if (other.melalui_anak_id === heir.id) other.melalui_anak_id = '';
        }
        markCategoryStale(spec.category);
        renderHeirs();
        renderCategoryVerifications();
        invalidateConsultation();
      };

      card.querySelector('[name="heir_gender"]').onchange = e => {
        heir.jenis_kelamin = e.target.value;
        invalidateConsultation();
      };
      card.querySelector('[name="heir_living"]').onchange = e => {
        heir.hidup_saat_pewaris_wafat = e.target.value === 'true';
        markCategoryStale(spec.category);
        renderHeirs();
        renderCategoryVerifications();
        invalidateConsultation();
      };
      card.querySelector('[name="heir_verified"]').onchange = e => {
        heir.hubungan_keluarga_terverifikasi = e.target.value === 'true';
        markCategoryStale(spec.category);
        renderHeirs();
        renderCategoryVerifications();
        invalidateConsultation();
      };
      card.querySelector('[name="heir_blocked"]').onchange = e => {
        heir.penghalang_waris = e.target.value === 'true';
        markCategoryStale(spec.category);
        renderHeirs();
        renderCategoryVerifications();
        invalidateConsultation();
      };
      const parentSelect = card.querySelector('[name="heir_parent"]');
      if (parentSelect) {
        parentSelect.onchange = e => {
          heir.melalui_anak_id = e.target.value;
          renderHeirs();
          invalidateConsultation();
        };
      }
    });
  }

  function renderCategoryVerifications() {
    const box = $('#category-verifications');
    box.innerHTML = CATEGORY_GROUPS.map(grp => {
      const st = categoryVerificationState[grp.key];
      const countsText = grp.fields
        .map(([, lbl, rels]) => `${lbl}: ${activeCountsByRelation(rels)}`)
        .join(', ');
      const totalInCat = activeCountsByRelation(grp.fields.flatMap(f => f[2]));
      const verifiedLabel = totalInCat === 0
        ? 'Terverifikasi: Tidak ada (0)'
        : `Terverifikasi sesuai daftar (${countsText})`;

      return `
        <div class="row" data-cat="${grp.key}" style="margin:0">
          <label style="margin-top:0">${esc(grp.label)}
            <select name="cat_verify_${grp.key}" data-cat="${grp.key}">
              <option value="" ${st.mode === '' ? 'selected' : ''}>Belum diketahui</option>
              <option value="verified" ${st.mode === 'verified' ? 'selected' : ''}>${esc(verifiedLabel)}</option>
              <option value="manual" ${st.mode === 'manual' ? 'selected' : ''}>Isi angka manual</option>
            </select>
            ${st.stale ? '<span class="muted" style="color:#8a5a00">Daftar kategori ini berubah; verifikasi ulang.</span>' : ''}
          </label>
          ${st.mode === 'manual' ? `
            <div class="grid">
              ${grp.fields.map(([fkey, flbl]) => `
                <label>${esc(flbl)}
                  <input type="number" min="0" name="manual_${fkey}" data-cat="${grp.key}" data-field="${fkey}" value="${esc(st.manual[fkey] ?? '')}" placeholder="Belum diketahui">
                </label>
              `).join('')}
            </div>
          ` : ''}
        </div>
      `;
    }).join('');

    box.querySelectorAll('select[data-cat]').forEach(sel => {
      sel.onchange = e => {
        const key = sel.dataset.cat;
        const st = categoryVerificationState[key];
        st.mode = e.target.value;
        st.stale = false;
        if (st.mode === 'manual') {
          const grp = CATEGORY_GROUPS.find(g => g.key === key);
          for (const [fkey, , rels] of grp.fields) {
            if (st.manual[fkey] === undefined) st.manual[fkey] = String(activeCountsByRelation(rels));
          }
        }
        renderCategoryVerifications();
        invalidateConsultation();
      };
    });

    box.querySelectorAll('input[data-field]').forEach(inp => {
      inp.oninput = e => {
        const st = categoryVerificationState[inp.dataset.cat];
        st.manual[inp.dataset.field] = e.target.value;
        invalidateConsultation();
      };
    });
  }

  function updatePolicyNote() {
    const val = $('#kebijakan_hukum').value;
    const found = POLICIES.find(p => p[0] === val);
    $('#policy-note').textContent = found ? found[2] : '';
  }

  function setAssetMode(nextMode, force = false) {
    if (nextMode === assetMode) return;
    if (!force) {
      if (nextMode === 'simple' && assets.some(a => a.nama.trim() || String(a.nilai_rupiah).trim())) {
        if (!window.confirm('Beralih ke Total Harta Sederhana akan menonaktifkan rincian aset dan pembagian barang CSP. Lanjutkan?')) {
          root.querySelector('input[name="asset_mode"][value="detailed"]').checked = true;
          return;
        }
      } else if (nextMode === 'detailed' && simpleTotal.trim()) {
        if (!window.confirm('Beralih ke Rincian Aset akan mengganti input total harta sederhana. Lanjutkan?')) {
          root.querySelector('input[name="asset_mode"][value="simple"]').checked = true;
          return;
        }
      }
    }
    assetMode = nextMode;
    $('#mode-opt-detailed').classList.toggle('active', assetMode === 'detailed');
    $('#mode-opt-simple').classList.toggle('active', assetMode === 'simple');
    $('#detailed-assets-box').classList.toggle('hidden', assetMode !== 'detailed');
    $('#simple-asset-box').classList.toggle('hidden', assetMode !== 'simple');
    root.querySelector(`input[name="asset_mode"][value="${assetMode}"]`).checked = true;
    updateEstateSummary();
    invalidateConsultation();
  }

  root.querySelectorAll('input[name="asset_mode"]').forEach(radio => {
    radio.onchange = e => setAssetMode(e.target.value);
  });

  $('#total_harta_sederhana').oninput = e => {
    simpleTotal = e.target.value;
    updateEstateSummary();
    invalidateConsultation();
  };

  $('#biaya_jenazah').oninput = () => { updateEstateSummary(); invalidateConsultation(); };
  $('#kewajiban_lain_terverifikasi').oninput = () => { updateEstateSummary(); invalidateConsultation(); };

  $('#add-asset').onclick = () => {
    assets.push({ nama: '', jenis: 'barang', nilai_rupiah: '' });
    renderAssets();
    updateEstateSummary();
    invalidateConsultation();
  };

  root.querySelectorAll('.chip[data-preset]').forEach(btn => {
    btn.onclick = () => {
      const base = btn.dataset.preset;
      const jenis = btn.dataset.jenis;
      const existing = new Set(assets.map(a => a.nama.trim().casefold ? a.nama.trim().toLowerCase() : a.nama.trim().toLowerCase()));
      let name = base;
      let n = 2;
      while (existing.has(name.toLowerCase())) name = `${base} ${n++}`;
      if (assets.length === 1 && !assets[0].nama.trim() && !String(assets[0].nilai_rupiah).trim()) {
        assets[0] = { nama: name, jenis, nilai_rupiah: '' };
      } else {
        assets.push({ nama: name, jenis, nilai_rupiah: '' });
      }
      renderAssets();
      updateEstateSummary();
      invalidateConsultation();
    };
  });

  $('#add-debt').onclick = () => {
    debts.push({ nama: '', nominal: '' });
    renderDebts();
    updateEstateSummary();
    invalidateConsultation();
  };

  $('#add-heirs-btn').onclick = () => {
    clearFieldErrors();
    const rel = $('#quick-relation').value;
    const countRaw = $('#quick-count').value;
    const count = parseIntStrict(countRaw);
    const spec = REL_MAP[rel];
    const pewarisGender = $('#jenis_kelamin_pewaris').value;

    if (!spec) {
      setError('err-heirs', 'Pilih hubungan keluarga terlebih dahulu.', $('#quick-relation'));
      return;
    }
    if (count === null || count < 1 || count > 50) {
      setError('err-heirs', 'Jumlah orang harus bilangan bulat antara 1 sampai 50.', $('#quick-count'));
      return;
    }
    const existingCount = heirs.filter(h => h.hubungan === rel).length;
    if (spec.max !== null && existingCount + count > spec.max) {
      setError('err-heirs', `${spec.label} maksimal berjumlah ${spec.max} orang dalam satu kasus (saat ini sudah ada ${existingCount}).`, $('#quick-count'));
      return;
    }
    if (rel === 'suami' && pewarisGender === 'laki_laki') {
      setError('err-heirs', 'Pewaris laki-laki tidak dapat memiliki ahli waris suami.', $('#quick-relation'));
      return;
    }
    if (rel === 'istri' && pewarisGender === 'perempuan') {
      setError('err-heirs', 'Pewaris perempuan tidak dapat memiliki ahli waris istri.', $('#quick-relation'));
      return;
    }

    const usedIds = new Set(heirs.map(h => h.id));
    for (let i = 0; i < count; i++) {
      while (usedIds.has('p' + nextHeirSeq)) nextHeirSeq++;
      const id = 'p' + nextHeirSeq++;
      usedIds.add(id);
      heirs.push({
        id,
        hubungan: rel,
        jenis_kelamin: spec.gender || 'laki_laki',
        hidup_saat_pewaris_wafat: true,
        hubungan_keluarga_terverifikasi: true,
        penghalang_waris: false,
        melalui_anak_id: '',
        generasi: 2,
        expanded: rel.startsWith('cucu_') || rel === 'ahli_waris_pengganti_khi',
      });
    }
    markCategoryStale(spec.category);
    renderHeirs();
    renderCategoryVerifications();
    invalidateConsultation();
  };

  $('#kebijakan_hukum').onchange = () => {
    updatePolicyNote();
    invalidateConsultation();
  };

  form.addEventListener('input', e => {
    if (e.target.closest('input, select, textarea')) {
      invalidateConsultation();
    }
  });

  form.addEventListener('change', e => {
    if (e.target.closest('select, input')) {
      if (e.target.name !== 'asset_mode' && !e.target.dataset.cat) {
        invalidateConsultation();
      }
    }
  });

  $('#reset-form').onclick = () => {
    const hasData = heirs.length > 0 || debts.length > 0 || simpleTotal.trim() !== '' ||
      assets.some(a => a.nama.trim() || String(a.nilai_rupiah).trim());
    if (hasData && !window.confirm('Kosongkan seluruh isian formulir dan hasil saat ini?')) return;
    form.reset();
    assetMode = 'detailed';
    simpleTotal = '';
    assets = [{ nama: '', jenis: 'barang', nilai_rupiah: '' }];
    debts = [];
    heirs = [];
    nextHeirSeq = 1;
    for (const key of Object.keys(categoryVerificationState)) {
      categoryVerificationState[key] = { mode: '', manual: {}, stale: false };
    }
    $('#mode-opt-detailed').classList.add('active');
    $('#mode-opt-simple').classList.remove('active');
    $('#detailed-assets-box').classList.remove('hidden');
    $('#simple-asset-box').classList.add('hidden');
    clearFieldErrors();
    renderAssets();
    renderDebts();
    renderHeirs();
    renderCategoryVerifications();
    updateEstateSummary();
    updatePolicyNote();
    invalidateConsultation();
    elResult.innerHTML = '<h2>Hasil Anda muncul di sini</h2><p class="muted">Lengkapi data harta, daftar ahli waris, dan verifikasi keluarga, lalu klik Hitung Pembagian Warisan. Tidak ada data yang disimpan.</p>';
  };

  $('#demo-case').onclick = () => {
    const hasData = heirs.length > 0 || debts.length > 0 ||
      assets.some(a => a.nama.trim() || String(a.nilai_rupiah).trim());
    if (hasData && !window.confirm('Muat contoh kasus sintetis? Data yang sedang Anda isi akan diganti.')) return;
    form.reset();
    setAssetMode('detailed', true);
    $('#jenis_kelamin_pewaris').value = 'laki_laki';
    $('#biaya_jenazah').value = '0';
    $('#kewajiban_lain_terverifikasi').value = '0';
    $('#aset_milik_pewaris_terverifikasi').value = 'true';
    $('#adaHartaBersama').value = 'false';
    $('#adaWasiatTerverifikasi').value = 'false';
    $('#kewajiban_diperiksa').value = 'true';
    assets = [
      { nama: 'Rumah', jenis: 'barang', nilai_rupiah: '300000000' },
      { nama: 'Mobil', jenis: 'barang', nilai_rupiah: '150000000' },
      { nama: 'Uang tunai', jenis: 'uang', nilai_rupiah: '150000000' },
    ];
    debts = [];
    nextHeirSeq = 1;
    heirs = [
      { id: 'p' + nextHeirSeq++, hubungan: 'anak_laki_laki', jenis_kelamin: 'laki_laki', hidup_saat_pewaris_wafat: true, hubungan_keluarga_terverifikasi: true, penghalang_waris: false, melalui_anak_id: '', generasi: 2, expanded: false },
      { id: 'p' + nextHeirSeq++, hubungan: 'anak_laki_laki', jenis_kelamin: 'laki_laki', hidup_saat_pewaris_wafat: true, hubungan_keluarga_terverifikasi: true, penghalang_waris: false, melalui_anak_id: '', generasi: 2, expanded: false },
    ];
    $('#faktaSilsilahLengkap').value = 'true';
    $('#ada_ahli_waris_lain').value = 'false';
    $('#ada_sengketa_atau_kondisi_khusus').value = 'false';
    $('#ayahHidup').value = 'false';
    $('#ibuHidup').value = 'false';
    $('#kakekDariAyahHidup').value = 'false';
    for (const key of Object.keys(categoryVerificationState)) {
      categoryVerificationState[key] = { mode: 'verified', manual: {}, stale: false };
    }
    $('#kebijakan_hukum').value = 'KHI_REVIEW';
    clearFieldErrors();
    renderAssets();
    renderDebts();
    renderHeirs();
    renderCategoryVerifications();
    updateEstateSummary();
    updatePolicyNote();
    invalidateConsultation();
    elResult.innerHTML = '<p><b>Contoh kasus sintetis dimuat</b> (2 anak laki-laki, aset Rumah + Mobil + Uang tunai = Rp 600.000.000). Klik <b>Hitung Pembagian Warisan →</b> untuk hasil aktual dari server.</p>';
  };

  function collectMissingVerifications() {
    const missing = [];
    const checkSelect = (id, label, section) => {
      if ($('#' + id).value === '') missing.push({ label, section, target: '#' + id });
    };
    checkSelect('aset_milik_pewaris_terverifikasi', 'Kepemilikan aset terverifikasi', 'Bagian 1');
    checkSelect('adaHartaBersama', 'Status harta bersama', 'Bagian 1');
    checkSelect('adaWasiatTerverifikasi', 'Status wasiat terverifikasi', 'Bagian 1');
    checkSelect('kewajiban_diperiksa', 'Pemeriksaan utang dan kewajiban', 'Bagian 1');
    checkSelect('faktaSilsilahLengkap', 'Kelengkapan daftar keluarga', 'Bagian 4');
    checkSelect('ada_ahli_waris_lain', 'Keberadaan ahli waris lain', 'Bagian 4');
    checkSelect('ada_sengketa_atau_kondisi_khusus', 'Sengketa atau kondisi khusus', 'Bagian 4');
    checkSelect('ayahHidup', 'Status hidup ayah', 'Bagian 4');
    checkSelect('ibuHidup', 'Status hidup ibu', 'Bagian 4');
    checkSelect('kakekDariAyahHidup', 'Status hidup kakek dari ayah', 'Bagian 4');
    for (const grp of CATEGORY_GROUPS) {
      const st = categoryVerificationState[grp.key];
      if (st.mode === '') {
        missing.push({ label: `Verifikasi kategori: ${grp.label}`, section: 'Bagian 4', target: `[name="cat_verify_${grp.key}"]` });
      } else if (st.mode === 'manual') {
        for (const [fkey, flbl] of grp.fields) {
          if (parseIntStrict(st.manual[fkey]) === null) {
            missing.push({ label: `${grp.label} (${flbl})`, section: 'Bagian 4', target: `[name="manual_${fkey}"]` });
          }
        }
      }
    }
    return missing;
  }

  function validateAndBuildPayload() {
    clearFieldErrors();
    let firstInvalid = null;
    const markInvalid = (errId, msg, el) => {
      setError(errId, msg, el);
      if (!firstInvalid && el) firstInvalid = el;
    };

    const gender = $('#jenis_kelamin_pewaris').value;
    if (!gender) markInvalid('err-jenis_kelamin_pewaris', 'Pilih jenis kelamin pewaris.', $('#jenis_kelamin_pewaris'));

    const parsedAssets = [];
    if (assetMode === 'simple') {
      const n = parseIntStrict(simpleTotal);
      if (n === null) {
        markInvalid('err-simple-total', 'Masukkan total harta berupa angka rupiah bulat nonnegatif.', $('#total_harta_sederhana'));
      } else {
        parsedAssets.push({ nama: 'Total harta terverifikasi', jenis: 'uang', nilai_rupiah: n });
      }
    } else {
      if (!assets.length) {
        markInvalid('err-assets', 'Tambahkan minimal satu aset.', $('#add-asset'));
      }
      const assetNames = new Set();
      assets.forEach((a, idx) => {
        const row = root.querySelector(`.asset-row[data-idx="${idx}"]`);
        const nameInput = row?.querySelector('[name="asset_nama"]');
        const valInput = row?.querySelector('[name="asset_nilai"]');
        const nm = a.nama.trim();
        const val = parseIntStrict(a.nilai_rupiah);
        if (!nm) markInvalid('err-assets', 'Setiap aset harus memiliki nama.', nameInput);
        else if (assetNames.has(nm.toLowerCase())) markInvalid('err-assets', `Nama aset duplikat: ${nm}. Gunakan nama unik.`, nameInput);
        else assetNames.add(nm.toLowerCase());
        if (val === null) markInvalid('err-assets', 'Nilai aset harus berupa integer rupiah nonnegatif (tanpa desimal/negatif).', valInput);
        if (nm && val !== null) parsedAssets.push({ nama: nm, jenis: a.jenis, nilai_rupiah: val });
      });
    }

    const parsedDebts = [];
    const debtNames = new Set();
    debts.forEach((d, idx) => {
      const row = root.querySelector(`.debt-row[data-idx="${idx}"]`);
      const nameInput = row?.querySelector('[name="debt_nama"]');
      const valInput = row?.querySelector('[name="debt_nominal"]');
      const nm = d.nama.trim();
      const val = parseIntStrict(d.nominal);
      if (!nm) markInvalid('err-debts', 'Setiap utang harus memiliki nama.', nameInput);
      else if (debtNames.has(nm.toLowerCase())) markInvalid('err-debts', `Nama utang duplikat: ${nm}.`, nameInput);
      else debtNames.add(nm.toLowerCase());
      if (val === null) markInvalid('err-debts', 'Nominal utang harus berupa integer rupiah nonnegatif.', valInput);
      if (nm && val !== null) parsedDebts.push({ nama: nm, nominal: val });
    });

    const funeral = parseIntStrict($('#biaya_jenazah').value);
    if (funeral === null) markInvalid('err-biaya_jenazah', 'Isi biaya jenazah dengan integer nonnegatif (isi 0 jika tidak ada).', $('#biaya_jenazah'));
    const otherOblig = parseIntStrict($('#kewajiban_lain_terverifikasi').value);
    if (otherOblig === null) markInvalid('err-kewajiban_lain_terverifikasi', 'Isi kewajiban lain dengan integer nonnegatif (isi 0 jika tidak ada).', $('#kewajiban_lain_terverifikasi'));

    if (!heirs.length) {
      markInvalid('err-heirs', 'Tambahkan minimal satu ahli waris atau kerabat.', $('#quick-relation'));
    }

    if (gender === 'laki_laki' && heirs.some(h => h.hubungan === 'suami')) {
      markInvalid('err-heirs', 'Pewaris laki-laki tidak boleh memiliki kerabat suami.', $('#jenis_kelamin_pewaris'));
    }
    if (gender === 'perempuan' && heirs.some(h => h.hubungan === 'istri')) {
      markInvalid('err-heirs', 'Pewaris perempuan tidak boleh memiliki kerabat istri.', $('#jenis_kelamin_pewaris'));
    }

    for (const h of heirs) {
      if (h.hubungan.startsWith('cucu_')) {
        const spec = REL_MAP[h.hubungan];
        const parent = heirs.find(p => p.id === h.melalui_anak_id);
        if (!parent || parent.hubungan !== spec.parentRelation) {
          h.expanded = true;
          renderHeirs();
          const card = root.querySelector(`.heir-card[data-id="${h.id}"] [name="heir_parent"]`);
          markInvalid('err-heirs', `${h.id} (${spec.label}) wajib memilih orang tua penghubung (${spec.parentRelation === 'anak_laki_laki' ? 'Anak laki-laki' : 'Anak perempuan'}).`, card);
        }
      }
    }

    if (firstInvalid) {
      firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
      firstInvalid.focus({ preventScroll: true });
      return null;
    }

    const triBool = id => {
      const v = $('#' + id).value;
      return v === '' ? null : v === 'true';
    };

    const fakta_kasus = {};
    for (const flag of ['faktaSilsilahLengkap', 'ayahHidup', 'ibuHidup', 'kakekDariAyahHidup', 'adaHartaBersama', 'adaWasiatTerverifikasi', 'kondisiKakekSudahDiverifikasi', 'kondisiGenerasiCucuTerverifikasi']) {
      const v = $('#' + flag).value;
      if (v !== '') fakta_kasus[flag] = v === 'true';
    }

    for (const grp of CATEGORY_GROUPS) {
      const st = categoryVerificationState[grp.key];
      if (st.mode === 'verified') {
        for (const [fkey, , rels] of grp.fields) {
          fakta_kasus[fkey] = activeCountsByRelation(rels);
        }
        if (grp.isGrandmother) fakta_kasus.kondisiNenekSudahDiverifikasi = true;
      } else if (st.mode === 'manual') {
        let allManualValid = true;
        for (const [fkey] of grp.fields) {
          const parsed = parseIntStrict(st.manual[fkey]);
          if (parsed !== null) fakta_kasus[fkey] = parsed;
          else allManualValid = false;
        }
        if (grp.isGrandmother && allManualValid) fakta_kasus.kondisiNenekSudahDiverifikasi = true;
      }
    }

    const ahli_waris = heirs.map(h => {
      const item = {
        id: h.id,
        hubungan: h.hubungan,
        jenis_kelamin: h.jenis_kelamin,
        hidup_saat_pewaris_wafat: h.hidup_saat_pewaris_wafat,
        hubungan_keluarga_terverifikasi: h.hubungan_keluarga_terverifikasi,
        penghalang_waris: h.penghalang_waris,
      };
      if (h.hubungan.startsWith('cucu_')) {
        item.melalui_anak_id = h.melalui_anak_id;
        item.generasi = 2;
      }
      return item;
    });

    return {
      jenis_kelamin_pewaris: gender,
      aset: parsedAssets,
      utang: parsedDebts,
      biaya_jenazah: funeral,
      kewajiban_lain_terverifikasi: otherOblig,
      aset_milik_pewaris_terverifikasi: triBool('aset_milik_pewaris_terverifikasi'),
      ada_ahli_waris_lain: triBool('ada_ahli_waris_lain'),
      ada_sengketa_atau_kondisi_khusus: triBool('ada_sengketa_atau_kondisi_khusus'),
      kebijakan_hukum: $('#kebijakan_hukum').value,
      ahli_waris,
      fakta_kasus,
    };
  }

  async function postJson(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const parsed = await res.json();
    if (!res.ok) throw new Error(JSON.stringify(parsed));
    return parsed;
  }

  function renderJumpButtons(missing) {
    if (!missing.length) return '';
    return `<p><b>Informasi yang masih perlu diisi/diverifikasi:</b></p><ul class="jump-list">${missing.map((m, i) => `<li>${esc(m.label)} (${esc(m.section)}) <button type="button" class="jump-btn" data-jump-idx="${i}">Lengkapi</button></li>`).join('')}</ul>`;
  }

  function bindJumpButtons(missing) {
    elResult.querySelectorAll('.jump-btn').forEach(btn => {
      btn.onclick = () => {
        const item = missing[Number(btn.dataset.jumpIdx)];
        const target = item && root.querySelector(item.target);
        if (target) {
          target.scrollIntoView({ behavior: 'smooth', block: 'center' });
          target.focus({ preventScroll: true });
        }
      };
    });
  }

  function renderResult(r, payloadSnapshot, missingBeforeSubmit) {
    elCsp.replaceChildren();
    if (r.status === 'SUCCESS' && r.valid) {
      const totalObligations = (r.total_utang || 0) + (r.biaya_jenazah || 0) + (r.kewajiban_lain_terverifikasi || 0);
      const individualRows = (r.pembagian_individual || []).map(p => {
        const spec = REL_MAP[p.hubungan];
        return `<tr>
          <td><b>${esc(p.id)}</b></td>
          <td>${esc(spec ? spec.label : p.hubungan)}</td>
          <td>${esc(p.bagian)}</td>
          <td><b>${money(p.nominal)}</b></td>
          <td>${esc(p.aturan || r.metode_pembagian)}</td>
        </tr>`;
      }).join('');

      const bars = (r.pembagian_individual || []).map(p => {
        const pct = r.harta_bersih > 0 ? Math.min(100, (100 * p.nominal) / r.harta_bersih) : 0;
        return `<p style="margin:8px 0 4px">${esc(p.id)} (${esc(REL_MAP[p.hubungan]?.label || p.hubungan)}) · ${money(p.nominal)}</p><div class="bar"><span style="width:${pct}%"></span></div>`;
      }).join('');

      const blockedRows = (r.ahli_waris_terhalang || []).flatMap(group =>
        (group.ids || []).map(id => {
          const relative = (r.kandidat || []).find(p => p.id === id);
          const label = REL_MAP[relative?.hubungan]?.label || group.ahli_waris;
          return `<tr>
          <td><b>${esc(id)}</b></td>
          <td>${esc(label)}</td>
          <td>${money(0)}</td>
          <td>${esc(group.alasan)}</td>
        </tr>`;
        })).join('');
      const blockedHtml = blockedRows
        ? `<h3>Anggota Keluarga Terhalang (Tidak Menerima Bagian)</h3>
           <table><tr><th>ID</th><th>Hubungan</th><th>Nominal</th><th>Alasan</th></tr>${blockedRows}</table>`
        : (r.ahli_waris_terhalang || []).length
          ? `<p>Kerabat terhalang: ${(r.ahli_waris_terhalang || []).map(x => `${esc(x.ahli_waris)} (${esc(x.alasan)})`).join(', ')}</p>`
          : '<p>Anggota keluarga terhalang: Tidak ada.</p>';
      const deceasedRows = (r.kandidat || []).filter(p => p.status_data === 'WAFAT_SEBELUM_PEWARIS')
        .map(p => `<tr><td><b>${esc(p.id)}</b></td>
          <td>${esc(REL_MAP[p.hubungan]?.label || p.hubungan)}</td>
          <td>${money(0)}</td><td>Wafat sebelum pewaris; bukan penerima bagian.</td></tr>`).join('');

      const decisionsHtml = (r.decisions || []).length
        ? `<ul>${r.decisions.map(d => `<li><b>${esc(d.source_rule)}</b> (${esc(d.share_type)}${d.relative_id ? `, ID ${esc(d.relative_id)}` : ''}): ${esc((d.sources || []).join('; '))}</li>`).join('')}</ul>`
        : '<p class="muted">Tidak ada rincian keputusan tambahan.</p>';

      const ayatHtml = (r.inferensi || []).length
        ? r.inferensi.map(a => `<p><b>${esc(a.code)} · ${esc(a.kodeAyat)}</b></p>${a.teksArab ? `<p class="arab" lang="ar" dir="rtl">${esc(a.teksArab)}</p>` : ''}${a.terjemahan ? `<p>${esc(a.terjemahan)}</p>` : ''}`).join('')
        : '<p class="muted">Lihat sumber hukum pada daftar keputusan KB di atas.</p>';

      const traceHtml = (r.trace || []).length
        ? `<ol>${r.trace.map(t => `<li>${esc(t)}</li>`).join('')}</ol>`
        : '';

      elResult.innerHTML = `
        <span class="status-badge ok">${esc(r.status)} · Pembagian Final</span>
        <div class="metric">Harta Bersih<strong>${money(r.harta_bersih)}</strong></div>
        <p>Total harta ${money(r.total_harta)} · Total kewajiban ${money(totalObligations)} (Utang ${money(r.total_utang)}, Jenazah ${money(r.biaya_jenazah)}, Lainnya ${money(r.kewajiban_lain_terverifikasi)})</p>
        <p>Metode pembagian: <b>${esc(r.metode_pembagian)}</b> · Total distribusi: <b>${money(r.total_distribusi)}</b></p>

        <h3>Pembagian Per Orang</h3>
        <table>
          <tr><th>ID</th><th>Ahli Waris</th><th>Bagian</th><th>Nominal</th><th>Jenis Hak / Aturan</th></tr>
          ${individualRows}
        </table>
        ${bars}
        ${blockedHtml}
        ${deceasedRows ? `<h3>Kerabat Penghubung yang Telah Wafat</h3><table><tr><th>ID</th><th>Hubungan</th><th>Nominal</th><th>Alasan</th></tr>${deceasedRows}</table>` : ''}

        <details open>
          <summary>Dasar Hukum &amp; Sumber Keputusan KB</summary>
          ${decisionsHtml}
          ${ayatHtml}
        </details>
        <details>
          <summary>Detail Penalaran (Akademik)</summary>
          <p class="muted">Aturan aktif: ${esc((r.aturan_aktif || []).join(', '))}</p>
          ${traceHtml}
        </details>
      `;

      if (assetMode === 'detailed') {
        renderCSP(payloadSnapshot, r);
      } else {
        elCsp.innerHTML = '<div class="panel"><h2>Pembagian Aset Fisik (CSP)</h2><p class="muted">Fitur distribusi barang fisik tidak aktif pada mode Total Harta Sederhana. Pilih "Rincian aset" di Bagian 1 untuk mengalokasikan rumah, mobil, atau aset lain.</p></div>';
      }
      return;
    }

    if (r.status === 'INCOMPLETE_DATA') {
      elResult.innerHTML = `
        <span class="status-badge warn">${esc(r.status)}</span>
        <div class="warn-box">
          <b>Data keluarga belum lengkap untuk menentukan pembagian final.</b>
          <p>${esc((r.reasons || []).join(' '))}</p>
        </div>
        ${renderJumpButtons(missingBeforeSubmit)}
      `;
      bindJumpButtons(missingBeforeSubmit);
      return;
    }

    if (r.status === 'NEEDS_EXPERT_REVIEW') {
      const candidatesSummary = (r.kandidat || []).map(p => `
        <tr>
          <td><b>${esc(p.id)}</b></td>
          <td>${esc(REL_MAP[p.hubungan]?.label || p.hubungan)}</td>
          <td>${esc(p.status_data)}</td>
        </tr>`).join('');
      const candidatesTech = (r.kandidat || []).map(p => `
        <tr>
          <td><b>${esc(p.id)}</b></td>
          <td>${esc((p.kelas_inferensi || []).join(', ') || '-')}</td>
        </tr>`).join('');
      elResult.innerHTML = `
        <span class="status-badge warn">${esc(r.status)} · Perlu Pemeriksaan Ahli</span>
        <div class="warn-box">
          <p>${esc((r.reasons || []).join(' '))}</p>
          <p><b>Tidak ada pembagian final.</b> Nominal rupiah tidak dikeluarkan sebelum kebijakan dan fakta memenuhi cakupan tervalidasi.</p>
        </div>
        ${missingBeforeSubmit.length ? renderJumpButtons(missingBeforeSubmit) : ''}
        ${candidatesSummary ? `<h3>Ringkasan Kandidat</h3><table><tr><th>ID</th><th>Hubungan</th><th>Status</th></tr>${candidatesSummary}</table>` : ''}
        ${candidatesTech ? `<details><summary>Detail Penalaran (Klasifikasi KB)</summary><table><tr><th>ID</th><th>Kelas Inferensi</th></tr>${candidatesTech}</table></details>` : ''}
      `;
      if (missingBeforeSubmit.length) bindJumpButtons(missingBeforeSubmit);
      return;
    }

    if (r.status === 'OUT_OF_SCOPE') {
      elResult.innerHTML = `
        <span class="status-badge err">${esc(r.status)} · Di Luar Cakupan</span>
        <div class="error">
          <p>Kasus ini berada di luar cakupan penalaran yang saat ini didukung oleh sistem.</p>
          <p>${esc((r.reasons || []).join(' '))}</p>
          <p><b>Tidak ada pembagian final.</b></p>
        </div>
      `;
      return;
    }

    elResult.innerHTML = `
      <span class="status-badge err">${esc(r.status)}</span>
      <div class="error">
        <p>${esc((r.reasons || [r.penjelasan || 'Data tidak dapat diproses.']).join(' '))}</p>
        <p>Tidak ada pembagian final.</p>
      </div>
    `;
  }

  function renderCSP(warisanPayload, warisanResult) {
    const recipientIds = (warisanResult.pembagian_individual || []).map(p => p.id);
    elCsp.innerHTML = `
      <div class="panel">
        <span class="eyebrow">ALOKASI ASET CSP</span>
        <h2>Pembagian Aset Setelah Kewajiban</h2>
        <p class="muted">Sesuaikan nilai setiap aset yang masih tersedia setelah kewajiban (isi 0 bila habis terpakai). Aset nonuang (barang, emas, piutang) harus utuh. Server menghitung ulang hak sebelum mencari alokasi.</p>
        ${warisanPayload.aset.map((a, i) => `
          <label>${esc(a.nama)} · ${esc(a.jenis)}
            <input type="number" min="0" name="res${i}" value="${a.nilai_rupiah}">
          </label>
        `).join('')}
        <label><input type="checkbox" name="settled" id="csp-settled">Saya mengonfirmasi utang, biaya jenazah, dan kewajiban telah diselesaikan; daftar aset residual di atas benar-benar tersedia.</label>
        <button id="solve" type="button" disabled>Cari Solusi Distribusi Aset</button>
        <div id="csp-result" aria-live="polite" style="margin-top:12px"></div>
      </div>
    `;

    const solveBtn = $('#solve');
    const settledBox = $('#csp-settled');
    const cspOut = $('#csp-result');
    let cspRevision = 0;

    elCsp.oninput = () => {
      cspRevision++;
      cspOut.replaceChildren();
      solveBtn.disabled = !settledBox.checked;
    };

    solveBtn.onclick = async () => {
      const ticket = ++cspRevision;
      const versionAtStart = consultationVersion;
      try {
        const residualAssets = [];
        for (let i = 0; i < warisanPayload.aset.length; i++) {
          const val = parseIntStrict(elCsp.querySelector(`[name="res${i}"]`).value);
          if (val === null) {
            cspOut.innerHTML = `<div class="error">Nilai residual untuk ${esc(warisanPayload.aset[i].nama)} harus integer nonnegatif.</div>`;
            return;
          }
          if (val > 0) residualAssets.push({ ...warisanPayload.aset[i], nilai_rupiah: val });
        }
        cspOut.textContent = 'Mencari solusi distribusi aset…';
        const res = await postJson('/api/csp/distribusi-aset', {
          warisan: warisanPayload,
          residual: {
            kewajiban_selesai: settledBox.checked,
            aset: residualAssets,
            penerima_ids: recipientIds,
          },
        });
        if (ticket !== cspRevision || versionAtStart !== consultationVersion || !cspOut.isConnected) return;
        if (res.alokasi) {
          cspOut.innerHTML = `<span class="status-badge ok">${esc(res.status)}</span>` +
            res.alokasi.map(a => `<p><b>${esc(a.id || a.nama)}</b>${a.hubungan ? ` (${esc(REL_MAP[a.hubungan]?.label || a.hubungan)})` : ''}: ${a.aset.map(x => esc(x.nama)).join(', ') || 'tanpa aset fisik'}; uang ${money(a.uang)} · total ${money(a.total)}</p>`).join('');
        } else {
          cspOut.innerHTML = `<div class="warn-box"><b>${esc(res.status)}</b><p>${esc((res.reasons || []).join(' '))} ${esc(res.saran || '')}</p></div>`;
        }
      } catch (err) {
        if (ticket === cspRevision && versionAtStart === consultationVersion) {
          cspOut.innerHTML = `<div class="error">${esc(err.message)}</div>`;
        }
      }
    };
  }

  form.onsubmit = async e => {
    e.preventDefault();
    const version = invalidateConsultation();
    const missing = collectMissingVerifications();
    const payload = validateAndBuildPayload();
    if (!payload) {
      elResult.innerHTML = '<div class="error"><p>Periksa kembali isian yang ditandai merah pada formulir.</p></div>';
      return;
    }

    if ($('#kewajiban_diperiksa').value !== 'true') {
      const reason = $('#kewajiban_diperiksa').value === 'false'
        ? 'Kewajiban dan utang harta belum selesai diperiksa.'
        : 'Konfirmasi pemeriksaan utang dan kewajiban masih belum diketahui.';
      renderResult({ status: 'INCOMPLETE_DATA', reasons: [reason] }, payload, missing);
      return;
    }

    elResult.textContent = 'Memproses penalaran warisan di server KB…';
    try {
      const result = await postJson('/api/warisan', payload);
      if (version !== consultationVersion) return;
      lastConsultation = { payload, result, assetMode };
      renderResult(result, payload, missing);
    } catch (err) {
      if (version === consultationVersion) {
        elResult.innerHTML = `<div class="error">${esc(err.message)}</div>`;
      }
    }
  };

  renderAssets();
  renderDebts();
  renderHeirs();
  renderCategoryVerifications();
  updateEstateSummary();
  updatePolicyNote();
})();
