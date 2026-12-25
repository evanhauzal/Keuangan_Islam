'use strict';
const page = document.body.dataset.page, isW = page === 'warisan', isTrade = page === 'zakat-perdagangan';
const app = document.getElementById('app');
const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const field = (label, name, type='text', extra='') => `<label>${label}<input name="${name}" type="${type}" ${extra}></label>`;
const select = (label, name, options) => `<label>${label}<select name="${name}">${options.map(([v,t])=>`<option value="${v}">${t}</option>`).join('')}</select></label>`;
const checkbox = (label, name) => `<label><input type="checkbox" name="${name}">${label}</label>`;
const fact = (label, name) => `<label>${label}<select name="${name}" required><option value="">Pilih berdasarkan fakta</option><option value="true">Ya</option><option value="false">Tidak</option></select></label>`;
const money = x => x == null ? 'Belum dapat ditentukan' : `Rp ${String(x).replace(/\B(?=(\d{3})+(?!\d))/g,'.')}`;
const goldMoney = x => `Rp ${Number(x).toLocaleString('id-ID', {minimumFractionDigits:2, maximumFractionDigits:2})}`;
let lastWarisan = null, historyRows = null, goldQuote = null, demoMode = false;
app.innerHTML = `<div class="layout"><div><form id="form"><section class="panel"><div class="actions"><button type="button" class="secondary" id="demo">Muat Contoh Kasus</button></div><p class="muted">Contoh adalah data sintetis demonstrasi, bukan data atau harga aktual.</p><h2>${isW?'Data pewaris':'Data perhitungan'}</h2><div class="grid" id="general"></div><div id="confirm"></div></section><section class="panel"><h2>Daftar aset</h2><p class="muted">Masukkan tiap aset satu kali dan gunakan nama unik.</p><div id="assets"></div><button class="secondary" type="button" id="add-asset">+ Tambah aset</button></section>${isW?'<section class="panel"><h2>Keluarga</h2><div class="grid" id="family"></div><div id="family-confirm"></div></section>':''}${isW||isTrade?'<section class="panel"><h2>Utang</h2><div id="debts"></div><button class="secondary" type="button" id="add-debt">+ Tambah utang</button></section>':''}${!isW?`<section class="panel"><h2>Riwayat haul</h2><p class="muted">Diperlukan minimum basis dan maksimum harga emas terverifikasi setiap hari hingga tanggal perhitungan. Basis perdagangan adalah basis bersih. Periode tetap hanya boleh dipakai jika fakta benar-benar terverifikasi untuk setiap hari.</p><div class="grid">${field('Mulai periode','history_start','date')}${field('Akhir periode','history_end','date')}${field('Minimum basis tetap','history_min')}${field('Maksimum harga emas tetap','history_max')}${select('Unit basis','history_unit',[['rupiah','Rupiah'],['gram_emas_murni','Gram emas murni']])}</div>${checkbox('Saya mengonfirmasi nilai tersebut benar untuk setiap hari dalam periode.','history_confirm')}<div class="actions"><button type="button" class="secondary" id="period">Gunakan periode terverifikasi</button></div><label>Atau impor CSV: tanggal,minimum_basis,maksimum_harga_emas<input type="file" id="csv" accept=".csv,text/csv"></label><p id="history-status" class="muted">Belum ada riwayat.</p></section>`:''}<div class="actions"><button type="submit">Jalankan konsultasi →</button></div></form></div><aside><div class="panel result"><span class="eyebrow">HASIL KONSULTASI</span><div id="result"><h2>Hasil Anda muncul di sini</h2><p class="muted">Lengkapi data, lalu jalankan konsultasi. Tidak ada data yang disimpan.</p></div></div><div id="csp"></div></aside></div>`;
const $ = s => document.querySelector(s), form = $('#form');
$('#general').innerHTML = isW ? select('Jenis kelamin pewaris','gender',[['laki_laki','Laki-laki'],['perempuan','Perempuan']]) + field('Biaya jenazah (Rp)','funeral','number','min="0" required') + field('Kewajiban lain terverifikasi (Rp)','other','number','min="0" required') : field('Tanggal perhitungan zakat (hari ini, WIB)','date','date','required readonly') + '<div><b>Harga emas acuan nisab</b><p id="gold-price-status" role="status" aria-live="polite">Mengambil harga dari Yahoo Finance…</p><button type="button" id="refresh-gold-price" class="secondary">Perbarui harga</button></div>' + (isTrade ? field('Nama usaha','business','text','required')+field('Tanggal mulai usaha','business_start','date','required'):'');
if(isW){$('#confirm').innerHTML=fact('Aset milik pewaris telah diverifikasi?','ownership'); const counts=[['jumlah_istri','Jumlah istri'],['jumlah_suami','Jumlah suami'],['jumlah_anak_laki_laki','Jumlah anak laki-laki'],['jumlah_anak_perempuan','Jumlah anak perempuan'],['jumlah_saudara_kandung','Jumlah saudara kandung'],['jumlah_saudara_seayah','Jumlah saudara seayah'],['jumlah_saudara_seibu','Jumlah saudara seibu']]; $('#family').innerHTML=counts.map(([n,l])=>field(l,n,'number','min="0" required')).join('')+fact('Ayah hidup?','ayah_hidup')+fact('Ibu hidup?','ibu_hidup'); $('#family-confirm').innerHTML=fact('Ada ahli waris lain di luar daftar?','other_heirs')+fact('Ada sengketa atau kondisi khusus?','special');}
function addAsset(a={}){
  const row=document.createElement('div');row.className='row asset';
  row.innerHTML=`<div class="grid">${field('Nama','nama','text','required')}${select('Jenis','jenis',(isW?[['barang','Barang'],['uang','Uang'],['emas','Emas'],['piutang','Piutang']]:isTrade?[['uang','Uang'],['emas','Emas'],['barang','Barang'],['piutang','Piutang']]:[['uang','Uang / tabungan'],['emas','Emas simpanan'],['barang','Barang dipakai pribadi']]))}${isW?'':select('Tujuan','tujuan',(isTrade?[['kas_usaha','Kas usaha'],['dijual_kembali','Dijual kembali'],['piutang_lancar','Piutang lancar'],['operasional','Operasional']]:a.jenis==='barang'?[['pribadi','Dipakai pribadi']]:[['simpanan','Simpanan']]))}${field('Nilai rupiah (bukan untuk emas zakat)','nilai_rupiah','text')}${!isW?field('Berat emas (gram)','berat_emas_gram')+field('Kadar emas (0–1)','kadar_emas')+(!isTrade?field('Tanggal pertama memiliki simpanan ini (bukan awal haul)','tanggal_mulai_milik','date'):'')+checkbox('Kepemilikan penuh terverifikasi','kepemilikan_penuh'):''}</div><button type="button" class="danger remove">Hapus</button>`;
  $('#assets').append(row);
  Object.entries(a).forEach(([k,v])=>{const e=row.querySelector(`[name="${k}"]`);if(e){if(e.type==='checkbox')e.checked=v;else e.value=v;}});
  if (!isW && !isTrade) {
    const kind = row.querySelector('[name="jenis"]');
    const purpose = row.querySelector('[name="tujuan"]');
    row.querySelector('[name="nilai_rupiah"]').closest('label').insertAdjacentHTML('beforeend', '<span class="muted" style="display:block">Masukkan angka saja, tanpa Rp atau titik pemisah ribuan.</span>');
    purpose.closest('label').insertAdjacentHTML('beforeend', '<span class="muted" style="display:block">Uang/emas yang disimpan: Simpanan. Barang untuk dipakai sendiri: Pribadi. Pilihan Pribadi bukan cara menandai tabungan milik pribadi.</span>');
    const ownedSince = row.querySelector('[name="tanggal_mulai_milik"]');
    ownedSince.closest('label').insertAdjacentHTML('beforeend', '<span class="muted" style="display:block">Tanggal pertama kali memiliki simpanan ini, bukan saat saldo mencapai nisab. Awal haul ditentukan dari riwayat nilai harian yang terus memenuhi nisab; setoran baru pada simpanan lama tidak otomatis mengulangnya.</span>');
    const toggleGoldFields = () => {
      const gold = kind.value === 'emas';
      const saving = kind.value === 'uang' || gold;
      purpose.innerHTML = saving ? '<option value="simpanan">Simpanan</option>' : '<option value="pribadi">Dipakai pribadi</option>';
      if (!saving) ownedSince.value = '';
      ownedSince.closest('label').style.display = saving ? '' : 'none';
      row.querySelector('[name="nilai_rupiah"]').closest('label').style.display = gold ? 'none' : '';
      for (const name of ['berat_emas_gram', 'kadar_emas']) {
        row.querySelector(`[name="${name}"]`).closest('label').style.display = gold ? '' : 'none';
      }
    };
    kind.addEventListener('change', toggleGoldFields);
    toggleGoldFields();
  }
  row.querySelector('.remove').onclick=()=>row.remove();
}
function addDebt(d={}){const row=document.createElement('div');row.className='row debt';row.innerHTML=`<div class="grid">${field('Nama','nama','text','required')}${field('Saldo belum dibayar (Rp)','nominal','text','required')}${isTrade?field('Tanggal jatuh tempo sekaligus','tanggal_jatuh_tempo','date'):''}</div>${isTrade?'<label>Jadwal angsuran lengkap (opsional): satu baris tanggal,nominal<textarea name="angsuran" placeholder="2027-01-01,10000000"></textarea></label>':''}<button type="button" class="danger remove">Hapus</button>`;$('#debts').append(row);Object.entries(d).forEach(([k,v])=>{let e=row.querySelector(`[name="${k}"]`);if(e)e.value=Array.isArray(v)?v.map(x=>`${x.tanggal_jatuh_tempo},${x.nominal}`).join('\n'):v;});row.querySelector('.remove').onclick=()=>row.remove();}
$('#add-asset').onclick=()=>addAsset(); if($('#add-debt'))$('#add-debt').onclick=()=>addDebt(); addAsset();
if (!isW && !isTrade) {
  $('#general').insertAdjacentHTML('beforebegin', '<ol class="muted"><li>Harga emas <b>acuan nisab</b> hari ini diambil otomatis dari Yahoo Finance, meski Anda tidak memiliki emas.</li><li>Catat hanya aset yang benar-benar Anda miliki, misalnya tabungan.</li><li>Tambahkan bukti riwayat harta untuk pemeriksaan haul.</li></ol>');
  $('#assets').insertAdjacentHTML('beforebegin', '<p class="muted">Tidak punya emas? Pilih jenis <b>Uang</b> untuk tabungan; tidak perlu membuat baris emas. Pada baris Uang, isi nilai rupiah dan tanggal mulai memiliki simpanan. Kolom berat dan kadar hanya muncul bila memilih jenis Emas.</p>');
  const historySection = form.querySelector('[name="history_start"]').closest('section');
  historySection.querySelector('h2').textContent = 'Bukti haul (riwayat kepemilikan)';
  historySection.querySelector('p.muted').textContent = 'Awal haul adalah hari pertama nilai simpanan terus memenuhi nisab, bukan tanggal mulai menabung atau hari saldo saat ini tercapai. Diperlukan nilai terendah harta dan harga emas tertinggi yang benar-benar terverifikasi setiap hari. Jika ada aset terpisah yang baru dimiliki di tengah riwayat gabungan, aplikasi akan meminta pemeriksaan ahli karena belum bisa memeriksa rinciannya per aset. Jangan menganggap dua tanggal saja cukup atau mencentang konfirmasi tanpa bukti harian.';
  form.querySelector('[name="history_max"]').closest('label').firstChild.textContent = 'Harga emas acuan tertinggi selama periode (Rp/gram)';
  form.querySelector('[name="history_unit"]').closest('label').insertAdjacentHTML('beforeend', '<span class="muted" style="display:block">Untuk tabungan rupiah pilih Rupiah. Pilih Gram emas murni hanya jika riwayat basis Anda memang dicatat dalam gram.</span>');
  const historyUnit = form.querySelector('[name="history_unit"]');
  const setHistoryMinLabel = () => {
    form.querySelector('[name="history_min"]').closest('label').firstChild.textContent = historyUnit.value === 'rupiah'
      ? 'Nilai simpanan terendah selama periode (Rp)'
      : 'Basis emas murni terendah selama periode (gram)';
  };
  historyUnit.addEventListener('change', setHistoryMinLabel);
  form.addEventListener('reset', () => queueMicrotask(setHistoryMinLabel));
  setHistoryMinLabel();
}
if (!isW) {
  const status = $('#gold-price-status');
  let refreshVersion = 0;
  async function refreshGoldPrice() {
    const version = ++refreshVersion;
    demoMode = false;
    goldQuote = null;
    set('date', '');
    status.textContent = 'Mengambil harga acuan terbaru dari Yahoo Finance…';
    try {
      const r = await fetch('/api/harga-emas', {cache:'no-store'});
      const quote = await r.json();
      if (version !== refreshVersion || demoMode) return;
      if (quote.status !== 'SUCCESS') throw Error((quote.reasons || ['Harga tidak tersedia.']).join(' '));
      goldQuote = quote;
      set('date', quote.tanggal_perhitungan);
      status.innerHTML = `${goldMoney(quote.harga_emas_per_gram)} / gram · ${esc(quote.tanggal_perhitungan)} (WIB)<br>${esc(quote.sumber_harga_emas)} · waktu emas ${esc(quote.waktu_emas)}, kurs ${esc(quote.waktu_kurs)}<br><small>${esc(quote.keterangan)} Harga dihitung ulang oleh server ketika formulir dikirim.</small>`;
    } catch (err) {
      if (version !== refreshVersion || demoMode) return;
      status.textContent = `Harga otomatis tidak tersedia: ${err.message} Coba perbarui saat koneksi dan pasar tersedia; nominal tidak akan direka.`;
      set('date', '');
    }
  }
  $('#refresh-gold-price').onclick = refreshGoldPrice;
  $('#demo').addEventListener('click', () => { refreshVersion++; });
  refreshGoldPrice();
}
let historicalSuggestion = null, historicalRequest = 0;
if (!isW) {
  const box = document.createElement('div');
  box.innerHTML = '<button type="button" class="secondary" id="fetch-history-price">Cari acuan tertinggi dari Yahoo selama periode</button><p id="historical-quote" class="muted" role="status" aria-live="polite">Harga historis Yahoo hanya acuan indikatif, bukan bukti seluruh hari haul.</p><button type="button" class="secondary" id="use-history-price" hidden>Isi kolom harga dari acuan (indikatif)</button><label id="historical-verification" hidden><input type="checkbox" id="verify-history-price"> Saya telah memverifikasi secara terpisah hari tanpa kutipan Yahoo, hari ini yang belum selesai, dan bahwa angka yang digunakan tidak lebih rendah dari maksimum sebenarnya selama periode.</label>';
  form.querySelector('[name="history_max"]').closest('label').after(box);
  const discard = () => {
    historicalRequest++;
    historicalSuggestion = null;
    $('#use-history-price').hidden = true;
    $('#historical-verification').hidden = true;
    $('#verify-history-price').checked = false;
  };
  for (const name of ['history_start', 'history_end']) {
    form.querySelector(`[name="${name}"]`).addEventListener('input', discard);
  }
  form.querySelector('[name="history_max"]').addEventListener('input', () => {
    if (historicalSuggestion) historicalSuggestion.used = false;
  });
  $('#demo').addEventListener('click', discard);
  $('#fetch-history-price').onclick = async () => {
    discard();
    const start = form.querySelector('[name="history_start"]').value;
    const end = form.querySelector('[name="history_end"]').value;
    if (!start || !end) { $('#historical-quote').textContent = 'Isi awal dan akhir periode dahulu.'; return; }
    const version = historicalRequest;
    $('#historical-quote').textContent = 'Mengambil riwayat harga Yahoo…';
    try {
      const r = await fetch(`/api/harga-emas/historis?mulai=${encodeURIComponent(start)}&akhir=${encodeURIComponent(end)}`, {cache:'no-store'});
      const quote = await r.json();
      if (version !== historicalRequest) return;
      if (quote.status !== 'SUCCESS') throw Error((quote.reasons || ['Riwayat tidak tersedia.']).join(' '));
      historicalSuggestion = {...quote, used:false};
      $('#historical-quote').textContent = `Acuan maksimum indikatif ${goldMoney(quote.harga_maksimum_indikatif)}/gram (${quote.tanggal_maksimum}), ${quote.jumlah_hari_berpasangan}/${quote.jumlah_hari_periode} hari berpasangan; ${quote.jumlah_hari_tanpa_pasangan} hari tanpa pasangan termasuk hari ini jika masih berjalan. ${quote.sumber}. Waktu emas ${quote.waktu_emas}, kurs ${quote.waktu_kurs}. ${quote.keterangan}`;
      $('#use-history-price').hidden = false;
    } catch (err) {
      if (version === historicalRequest) $('#historical-quote').textContent = `Acuan historis tidak tersedia: ${err.message}`;
    }
  };
  $('#use-history-price').onclick = () => {
    if (!historicalSuggestion) return;
    const max = form.querySelector('[name="history_max"]');
    max.value = historicalSuggestion.harga_maksimum_indikatif;
    max.dispatchEvent(new Event('input', {bubbles:true}));
    historicalSuggestion.used = true;
    $('#historical-verification').hidden = false;
    $('#verify-history-price').checked = false;
    $('#historical-quote').textContent += ' Kolom diisi sebagai acuan saja; konfirmasi harga dan hari yang tidak tercakup sebelum memakai periode sebagai bukti.';
  };
}
function get(row,n){return row.querySelector(`[name="${n}"]`)?.value ?? ''} function val(n){return get(form,n)} function checked(n){let e=form.querySelector(`[name="${n}"]`);return e.type==='checkbox'?e.checked:e.value==='true'}
function int(s){if(!/^\d+$/.test(s)||!Number.isSafeInteger(Number(s))) throw Error('Nilai rupiah dan jumlah warisan harus integer nonnegatif dalam batas aman browser.');return Number(s)}
function period(start,end,min,max){let d=new Date(start+'T00:00:00Z'), stop=new Date(end+'T00:00:00Z');if(!start||!end||!min||!max||isNaN(d)||isNaN(stop)||d>stop||(stop-d)/86400000>10000)throw Error('Periode dan nilai riwayat tidak valid.');let rows=[];while(d<=stop){rows.push({tanggal:d.toISOString().slice(0,10),minimum_basis:min,maksimum_harga_emas:max});d.setUTCDate(d.getUTCDate()+1)}return rows}
if(!isW){['history_start','history_end','history_min','history_max','history_confirm','history_unit'].forEach(n=>form.querySelector(`[name=${n}]`).addEventListener('change',()=>{historyRows=null;$('#history-status').textContent='Riwayat berubah; muat ulang periode atau CSV.'}));$('#period').onclick=()=>{try{if(!checked('history_confirm'))throw Error('Konfirmasi fakta harian diperlukan.');historyRows=period(val('history_start'),val('history_end'),val('history_min'),val('history_max'));$('#history-status').textContent=`${historyRows.length} hari dimuat dari periode yang Anda konfirmasi.`}catch(e){historyRows=null;$('#history-status').textContent=e.message}};$('#csv').onchange=async e=>{try{let lines=(await e.target.files[0].text()).trim().split(/\r?\n/);if(lines.shift().trim()!=='tanggal,minimum_basis,maksimum_harga_emas')throw Error('Header CSV harus tanggal,minimum_basis,maksimum_harga_emas');historyRows=lines.map(line=>{let v=line.split(',');if(v.length!==3)throw Error('Baris CSV tidak valid.');return {tanggal:v[0].trim(),minimum_basis:v[1].trim(),maksimum_harga_emas:v[2].trim()}});$('#history-status').textContent=`${historyRows.length} hari dimuat dari CSV; pastikan semua fakta terverifikasi.`}catch(err){historyRows=null;$('#history-status').textContent=err.message}};}
// Editing a verified period invalidates its old confirmation and preview.
if (!isW) {
  const periodInputs = new Set(['history_start', 'history_end', 'history_min', 'history_max', 'history_unit']);
  form.addEventListener('input', e => {
    if (!periodInputs.has(e.target.name)) return;
    historyRows = null;
    form.querySelector('[name="history_confirm"]').checked = false;
    $('#history-status').textContent = 'Periode berubah; konfirmasi kembali nilai harian sebelum konsultasi.';
  });
  for (const name of periodInputs) {
    form.querySelector(`[name="${name}"]`).addEventListener('change', () => {
      $('#history-status').textContent = 'Periode berubah; konfirmasi kembali nilai harian sebelum konsultasi.';
    });
  }
  form.querySelector('[name="history_confirm"]').addEventListener('change', () => {
    if (checked('history_confirm') && ['history_start', 'history_end', 'history_min', 'history_max'].every(n => val(n))) {
      $('#history-status').textContent = 'Periode dikonfirmasi; riwayat akan dimuat saat konsultasi dijalankan.';
    }
  });
}
function confirmedPeriodForSubmit() {
  if (isW || historyRows || !checked('history_confirm')) return null;
  if (!['history_start', 'history_end', 'history_min', 'history_max'].every(n => val(n))) return null;
  return period(val('history_start'), val('history_end'), val('history_min'), val('history_max'));
}
function collect(){const rows=[...document.querySelectorAll('.asset')];let aset=rows.map((r,i)=>{let a={nama:get(r,'nama'),jenis:get(r,'jenis')};if(isW){a.nilai_rupiah=int(get(r,'nilai_rupiah'));return a}a.id='A'+(i+1);a.tujuan=get(r,'tujuan');a.kepemilikan_penuh=r.querySelector('[name=kepemilikan_penuh]').checked;if(a.jenis==='emas'){a.berat_emas_gram=get(r,'berat_emas_gram');a.kadar_emas=get(r,'kadar_emas')}else a.nilai_rupiah=get(r,'nilai_rupiah');if(!isTrade&&get(r,'tanggal_mulai_milik'))a.tanggal_mulai_milik=get(r,'tanggal_mulai_milik');return a});let debts=[...document.querySelectorAll('.debt')].map((r,i)=>{let d={nama:get(r,'nama'),nominal:isW?int(get(r,'nominal')):get(r,'nominal')};if(isTrade){d.id='U'+(i+1);let t=get(r,'angsuran').trim();d.angsuran=t?t.split(/\r?\n/).map(line=>{let v=line.split(',');if(v.length!==2)throw Error('Jadwal harus tanggal,nominal per baris.');return {tanggal_jatuh_tempo:v[0].trim(),nominal:v[1].trim()}}):[];if(t)d.jadwal_lengkap=true;else d.tanggal_jatuh_tempo=get(r,'tanggal_jatuh_tempo')}return d});if(isW){let family={};['jumlah_istri','jumlah_suami','jumlah_anak_laki_laki','jumlah_anak_perempuan','jumlah_saudara_kandung','jumlah_saudara_seayah','jumlah_saudara_seibu'].forEach(n=>family[n]=int(val(n)));family.ayah_hidup=checked('ayah_hidup');family.ibu_hidup=checked('ibu_hidup');return {jenis_kelamin_pewaris:val('gender'),aset,utang:debts,biaya_jenazah:int(val('funeral')),kewajiban_lain_terverifikasi:int(val('other')),aset_milik_pewaris_terverifikasi:checked('ownership'),keluarga:family,ada_ahli_waris_lain:checked('other_heirs'),ada_sengketa_atau_kondisi_khusus:checked('special')}}let d={jenis_konsultasi:isTrade?'zakat_perdagangan':'zakat_mal',tanggal_perhitungan:val('date'),aset};if(demoMode){d.harga_emas_per_gram='1500000';d.tanggal_harga_emas='2026-11-19';d.sumber_harga_emas='Harga ilustrasi demonstrasi'}else{if(!goldQuote)throw Error('Harga emas otomatis belum tersedia. Coba Perbarui harga.');d.harga_otomatis=true}if(historyRows)d.riwayat={jenis_bukti:'minimum_harian_terverifikasi',unit:val('history_unit'),catatan:historyRows};if(isTrade){d.nama_usaha=val('business');d.tanggal_mulai_usaha=val('business_start');d.utang=debts}return d}
async function post(url,data){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});let body=await r.json();if(!r.ok)throw Error(JSON.stringify(body));return body}
function detail(title, content){return `<details><summary>${title}</summary>${content}</details>`}
function display(r){let out=$('#result');if(r.status!=='SUCCESS'){out.innerHTML=`<div class="error"><b>${esc(r.status)}</b><p>${esc((r.reasons||[r.penjelasan||'Data tidak dapat diproses']).join(' '))}</p></div>`;return}let html=`<p class="eyebrow">${esc(r.status)}</p>`;if(isW){html+=`<div class="metric">Harta bersih<strong>${money(r.harta_bersih)}</strong></div><p>Total harta ${money(r.total_harta)} · Utang ${money(r.total_utang)} · Biaya dan kewajiban lain ${money(r.biaya_jenazah+r.kewajiban_lain_terverifikasi)}</p><p>Metode: <b>${esc(r.metode_pembagian)}</b></p><table><tr><th>Ahli waris</th><th>Bagian</th><th>Nominal individual</th></tr>${r.pembagian.map(g=>`<tr><td>${esc(g.ahli_waris)} (${g.jumlah})</td><td>${esc(g.bagian_total)}</td><td>${g.nominal_individual.map(money).join('<br>')}</td></tr>`).join('')}</table>${r.pembagian.map(g=>`<p>${esc(g.ahli_waris)} · ${money(g.nominal_total)}</p><div class="bar"><span style="width:${Math.min(100,100*g.nominal_total/r.harta_bersih)}%"></span></div>`).join('')}<p>Terhalang: ${r.ahli_waris_terhalang.map(x=>esc(x.ahli_waris)+' ('+esc(x.alasan)+')').join(', ')||'Tidak ada hasil penghalang'}</p>`}else{html+=`<div class="metric">Basis zakat<strong>${money(r.basis_zakat)}</strong></div><p>Aset terhitung ${money(r.total_aset_terhitung)} · Dikecualikan ${money(r.total_aset_dikecualikan)} · Pengurang ${money(r.total_pengurang)}</p><p>Nisab ${money(r.nisab_rupiah)}: ${r.nisab_terpenuhi?'terpenuhi':'belum terpenuhi'}<br>Haul: ${r.haul_terpenuhi?'terpenuhi':'belum terpenuhi'}<br>Status kewajiban: <b>${esc(r.status_kewajiban)}</b></p><div class="metric">Nominal zakat<strong>${money(r.nominal_zakat)}</strong></div><table><tr><th>Aset</th><th>Klasifikasi / aturan</th><th>Nilai</th></tr>${r.aset.map(a=>`<tr><td>${esc(a.nama)}</td><td>${esc(a.kelas)} · ${esc(a.aturan)}<br>${esc(a.ketentuan)}</td><td>${money(a.nilai_rupiah)}</td></tr>`).join('')}</table>`+detail('Bukti haul dan utang',`<pre>${esc(JSON.stringify({haul:r.bukti_haul,utang:r.utang},null,2))}</pre>`)}html+=`<p>Aturan aktif: ${esc(r.aturan_aktif.join(', '))}</p>`+detail('Reasoning trace',`<ol>${r.trace.map(t=>`<li>${esc(t)}</li>`).join('')}</ol>`);let ayat=isW?r.inferensi:[...r.aset.flatMap(a=>a.dalil.map(d=>({kodeAyat:d.kode,teksArab:d.arab,terjemahan:d.terjemahan,code:a.aturan}))),...r.inferensi_kewajiban];html+=detail('Dalil dan aturan',ayat.map(a=>`<p><b>${esc(a.code)} · ${esc(a.kodeAyat)}</b></p><p class="arab" lang="ar" dir="rtl">${esc(a.teksArab)}</p><p>${esc(a.terjemahan)}</p>`).join(''));out.innerHTML=html}
let consultationVersion = 0;
function resetConsultation() {
  consultationVersion++;
  lastWarisan = null;
  for (const id of ['#result', '#individual-result', '#csp']) {
    const el = $(id);
    if (el) el.replaceChildren();
  }
  return consultationVersion;
}
// Edits, row operations and native invalid submissions can bypass onsubmit.
for (const event of ['input', 'invalid', 'reset']) {
  document.addEventListener(event, e => { if (e.target.closest('form')) resetConsultation(); }, true);
}
document.addEventListener('click', e => {
  if (e.target.closest('form button[type="button"]')) resetConsultation();
}, true);
form.onsubmit = async e => {
  e.preventDefault();
  const version = resetConsultation();
  try {
    const data = collect();
    if (!isW && historicalSuggestion?.used && !$('#verify-history-price').checked &&
        (historyRows || checked('history_confirm'))) {
      throw Error('Harga Yahoo hanya mencakup hari yang berpasangan. Verifikasi hari tanpa kutipan dan batas maksimum periode secara terpisah, lalu centang konfirmasi harga sebelum menggunakan periode.');
    }
    if (!isW && !data.riwayat) {
      const rows = confirmedPeriodForSubmit();
      if (rows) {
        historyRows = rows;
        data.riwayat = {jenis_bukti:'minimum_harian_terverifikasi', unit:val('history_unit'), catatan:rows};
        $('#history-status').textContent = `${rows.length} hari dimuat dari periode yang Anda konfirmasi.`;
      }
    }
    $('#result').textContent = 'Memproses inferensi Jena…';
    const result = await post('/api/' + page, data);
    if (version !== consultationVersion) return;
    display(result);
    if (!isW && result.status === 'SUCCESS') {
      const note = document.createElement('p');
      note.id = 'gold-price-evidence';
      note.textContent = `${goldMoney(result.harga_emas_per_gram)} / gram (${result.tanggal_harga_emas}); ${result.sumber_harga_emas}. ` +
        (result.acuan_harga_emas ? `Waktu emas ${result.acuan_harga_emas.waktu_emas}, kurs ${result.acuan_harga_emas.waktu_kurs}. ${result.acuan_harga_emas.keterangan}` : 'Harga demonstrasi, bukan kutipan pasar.');
      $('#result .metric').insertAdjacentElement('afterend', note);
    }
    if (!isW && !isTrade && result.status === 'SUCCESS') {
      const evidence = result.bukti_haul;
      const paragraph = document.createElement('p');
      paragraph.id = 'haul-start-explanation';
      paragraph.textContent = evidence.mulai_nisab_berkelanjutan
        ? `Awal periode nisab berkelanjutan menurut riwayat: ${evidence.mulai_nisab_berkelanjutan}. Perkiraan genap satu tahun Hijriah: ${evidence.anniversary}. ${result.haul_terpenuhi ? 'Haul terverifikasi.' : 'Haul belum terpenuhi.'}`
        : 'Belum ada periode nisab berkelanjutan yang terbukti dalam riwayat.';
      $('#result .metric').insertAdjacentElement('afterend', paragraph);
    }
    if (isW && result.status === 'SUCCESS' && result.valid === true) {
      lastWarisan = data;
      showCSP(data);
    }
  } catch (err) {
    if (version === consultationVersion) $('#result').textContent = err.message;
  }
};
function showCSP(data) {
  const panel = $('#csp');
  panel.innerHTML = `<div class="panel"><h2>Pembagian aset setelah kewajiban</h2><p class="muted">Masukkan nilai setiap aset yang masih tersedia; isi nol bila habis. Aset nonuang harus utuh. Server memeriksa kembali hak setiap penerima.</p>${data.aset.map((a,i)=>field(esc(a.nama)+' · '+esc(a.jenis),'res'+i,'number',`min="0" value="${a.nilai_rupiah}"`)).join('')}${checkbox('Kewajiban telah diselesaikan; daftar residual benar-benar tersedia.','settled')}<button id="solve" type="button" disabled>Cari Solusi Distribusi Aset</button><div id="csp-result" aria-live="polite"></div></div>`;
  const solve = $('#solve'), output = $('#csp-result');
  let revision = 0;
  panel.oninput = () => {
    revision++;
    output.replaceChildren();
    solve.disabled = !checkedOutside('settled');
  };
  solve.onclick = async () => {
    const ticket = ++revision;
    try {
      const residual = {kewajiban_selesai: checkedOutside('settled'), aset: data.aset.map((a,i)=>({...a,nilai_rupiah:int(panel.querySelector(`[name=res${i}]`).value)})).filter(a=>a.nilai_rupiah>0)};
      output.textContent = 'Mencari solusi…';
      const r = await post('/api/csp/distribusi-aset',{warisan:data,residual});
      if (ticket !== revision || !output.isConnected) return;
      output.innerHTML = `<h3>${esc(r.status)}</h3>` + (r.alokasi ? r.alokasi.map(a=>`<p><b>${esc(a.nama)}</b>: ${a.aset.map(x=>esc(x.nama)).join(', ')||'tanpa aset fisik'}; uang ${money(a.uang)} · total ${money(a.total)}</p>`).join('') : `<p>${esc((r.reasons||[]).join(' '))} ${esc(r.saran||'')}</p>`);
    } catch (e) { if (ticket === revision) output.textContent = e.message; }
  };
}
function checkedOutside(n){return document.querySelector(`[name=${n}]`).checked}
function set(n,v){let e=form.querySelector(`[name="${n}"]`);if(e){if(e.type==='checkbox')e.checked=v;else e.value=v}}
$('#demo').onclick=()=>{form.reset();$('#assets').innerHTML='';if($('#debts'))$('#debts').innerHTML='';if(isW){set('gender','laki_laki');set('funeral',0);set('other',0);set('ownership',true);['ayah_hidup','ibu_hidup','other_heirs','special'].forEach(n=>set(n,false));['jumlah_istri','jumlah_suami','jumlah_anak_perempuan','jumlah_saudara_kandung','jumlah_saudara_seayah','jumlah_saudara_seibu'].forEach(n=>set(n,0));set('jumlah_anak_laki_laki',2);addAsset({nama:'Rumah',jenis:'barang',nilai_rupiah:300000000});addAsset({nama:'Mobil',jenis:'barang',nilai_rupiah:150000000});addAsset({nama:'Uang tunai',jenis:'uang',nilai_rupiah:150000000})}else{set('date','2026-11-19');set('price',1500000);set('price_date','2026-11-19');set('source','Harga ilustrasi demonstrasi');set('history_start','2025-11-01');set('history_end','2026-11-19');set('history_max',1500000);set('history_unit','rupiah');set('history_min',isTrade?260000000:170000000);set('history_confirm',true);historyRows=period(val('history_start'),val('history_end'),val('history_min'),val('history_max'));$('#history-status').textContent=`${historyRows.length} hari sintetis demonstrasi dimuat; bukan bukti riil.`;if(isTrade){set('business','Toko');set('business_start','2025-01-01');[{nama:'Kas',jenis:'uang',tujuan:'kas_usaha',nilai_rupiah:100000000},{nama:'Stok',jenis:'barang',tujuan:'dijual_kembali',nilai_rupiah:150000000},{nama:'Piutang',jenis:'piutang',tujuan:'piutang_lancar',nilai_rupiah:50000000},{nama:'Toko',jenis:'barang',tujuan:'operasional',nilai_rupiah:500000000}].forEach(a=>addAsset({...a,kepemilikan_penuh:true}));addDebt({nama:'Utang pemasok',nominal:40000000,tanggal_jatuh_tempo:'2027-01-01'});addDebt({nama:'Jangka panjang',nominal:100000000,tanggal_jatuh_tempo:'2029-01-01'})}else addAsset({nama:'Simpanan',jenis:'uang',tujuan:'simpanan',nilai_rupiah:170000000,tanggal_mulai_milik:'2025-01-01',kepemilikan_penuh:true})}$('#result').innerHTML='<p>Data sintetis dimuat. Jalankan konsultasi untuk hasil aktual.</p>';$('#csp').innerHTML='';lastWarisan=null};
if (!isW) {
  const loadDemo = $('#demo').onclick;
  $('#demo').onclick = () => {
    loadDemo();
    demoMode = true;
    goldQuote = null;
    $('#gold-price-status').textContent = 'Mode contoh: Rp 1.500.000/gram (19-11-2026), angka sintetis; bukan harga pasar. Klik Perbarui harga untuk kembali ke harga otomatis hari ini.';
  };
}
