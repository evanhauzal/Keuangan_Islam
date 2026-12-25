import pytest
from playwright.sync_api import expect

from tests.test_tahap3c import core_case
from tests.test_tahap3e import balanced


def open_page(page, path):
    assert page.goto('/' + path + '.html').ok


def control(box, name, value):
    el = box.locator(f'[name="{name}"]')
    text = str(value).lower() if isinstance(value, bool) else str(value)
    if el.evaluate('e => e.tagName') == 'SELECT':
        el.select_option(text)
    else:
        el.fill(text)


def submit(page, button, path):
    with page.expect_response(lambda r: r.url.endswith('/api/' + path)
                              and r.request.method == 'POST') as received:
        button.click()
    r = received.value
    assert r.ok and r.request.post_data_json
    return r.json(), r.request.post_data_json


def amount(n):
    return f'Rp {n:,}'.replace(',', '.')


def fill_unified_warisan(page, data, *, use_simple_estate=True, omit_facts=(), duplicate_id=None, bad_gender=False):
    open_page(page, 'warisan')
    assert page.locator('form').count() == 1
    assert page.locator('form button[type=submit]').count() == 1
    f = page.locator('#warisan-form')

    control(f, 'jenis_kelamin_pewaris', data['jenis_kelamin_pewaris'])
    if use_simple_estate:
        f.locator('input[name="asset_mode"][value="simple"]').check()
        control(f, 'total_harta_sederhana', data['aset'][0]['nilai_rupiah'])
    else:
        f.locator('input[name="asset_mode"][value="detailed"]').check()
        for idx, asset in enumerate(data['aset']):
            if idx > 0:
                f.locator('#add-asset').click()
            row = f.locator('.asset-row').nth(idx)
            control(row, 'asset_nama', asset['nama'])
            control(row, 'asset_jenis', asset['jenis'])
            control(row, 'asset_nilai', asset['nilai_rupiah'])

    for idx, debt in enumerate(data.get('utang', [])):
        f.locator('#add-debt').click()
        row = f.locator('.debt-row').nth(idx)
        control(row, 'debt_nama', debt['nama'])
        control(row, 'debt_nominal', debt['nominal'])

    control(f, 'biaya_jenazah', data.get('biaya_jenazah', 0))
    control(f, 'kewajiban_lain_terverifikasi', data.get('kewajiban_lain_terverifikasi', 0))
    control(f, 'aset_milik_pewaris_terverifikasi', data['aset_milik_pewaris_terverifikasi'])

    facts = data.get('fakta_kasus', {})
    for flag in ('adaHartaBersama', 'adaWasiatTerverifikasi'):
        if flag in facts and flag not in omit_facts:
            control(f, flag, facts[flag])
    control(f, 'kewajiban_diperiksa', True)

    id_map = {}
    for idx, person in enumerate(data['ahli_waris']):
        f.locator('#quick-relation').select_option(person['hubungan'])
        f.locator('#quick-count').fill('1')
        f.locator('#add-heirs-btn').click()
        card = f.locator('.heir-card').last
        assigned_id = card.get_attribute('data-id')
        id_map[person['id']] = assigned_id
        if card.locator('.heir-detail.hidden').count() > 0:
            card.locator('.toggle-detail').click()
        if person['hubungan'] == 'ahli_waris_pengganti_khi' or bad_gender:
            gender_sel = card.locator('[name="heir_gender"]')
            if not gender_sel.is_disabled():
                gender_sel.select_option(person['jenis_kelamin'])
        control(card, 'heir_living', person['hidup_saat_pewaris_wafat'])
        control(card, 'heir_verified', person['hubungan_keluarga_terverifikasi'])
        control(card, 'heir_blocked', person['penghalang_waris'])
        if person['hubungan'].startswith('cucu_'):
            parent_ref = id_map.get(person['melalui_anak_id'], '')
            if parent_ref:
                card.locator('[name="heir_parent"]').select_option(parent_ref)

    control(f, 'ada_ahli_waris_lain', data['ada_ahli_waris_lain'])
    control(f, 'ada_sengketa_atau_kondisi_khusus', data['ada_sengketa_atau_kondisi_khusus'])
    if facts.get('kondisiGenerasiCucuTerverifikasi') is True:
        details = f.locator('#extra-verification-details')
        if details.get_attribute('open') is None:
            details.locator('summary').click()
    for flag in ('faktaSilsilahLengkap', 'ayahHidup', 'ibuHidup', 'kakekDariAyahHidup',
                 'kondisiGenerasiCucuTerverifikasi'):
        if flag in facts and flag not in omit_facts:
            control(f, flag, facts[flag])

    cat_map = [
        ('spouse', ('jumlahIstri', 'jumlahSuami')),
        ('children', ('jumlahAnak', 'jumlahAnakLakiLaki', 'jumlahAnakPerempuan')),
        ('paternal_gc', ('jumlahCucuLakiLakiGarisPutra', 'jumlahCucuPerempuanGarisPutra')),
        ('full_siblings', ('jumlahSaudaraKandungLakiLaki', 'jumlahSaudaraKandungPerempuan')),
        ('paternal_siblings', ('jumlahSaudaraSeayahLakiLaki', 'jumlahSaudaraSeayahPerempuan')),
        ('maternal_siblings', ('jumlahSaudaraSeibuTotal',)),
        ('grandmothers', ('jumlahNenekPenerimaLayak',)),
    ]
    for cat_key, keys in cat_map:
        if any(k in omit_facts for k in keys):
            continue
        if all(k in facts for k in keys) and (cat_key != 'grandmothers' or facts.get('kondisiNenekSudahDiverifikasi') is True):
            f.locator(f'[name="cat_verify_{cat_key}"]').select_option('manual')
            for k in keys:
                control(f, f'manual_{k}', facts[k])

    if data.get('kebijakan_hukum'):
        control(f, 'kebijakan_hukum', data['kebijakan_hukum'])

    r, sent = submit(page, f.locator('[type=submit]'), 'warisan')
    out = page.locator('#result')
    expect(out).to_contain_text(r['status'])
    out.scroll_into_view_if_needed()
    return r, sent, out, id_map


def test_unified_form_structure_quick_add_and_stable_ids(page):
    open_page(page, 'warisan')
    assert page.locator('form').count() == 1
    assert page.locator('form button[type=submit]').count() == 1
    assert page.locator('#individual-form').count() == 0

    f = page.locator('#warisan-form')
    # Quick-add 3 sons -> p1, p2, p3
    f.locator('#quick-relation').select_option('anak_laki_laki')
    f.locator('#quick-count').fill('3')
    f.locator('#add-heirs-btn').click()
    cards = f.locator('.heir-card')
    expect(cards).to_have_count(3)
    assert [cards.nth(i).get_attribute('data-id') for i in range(3)] == ['p1', 'p2', 'p3']

    # Delete p2 -> p1 and p3 keep their IDs; next added gets p4
    cards.nth(1).locator('.remove-heir').click()
    expect(cards).to_have_count(2)
    assert [cards.nth(i).get_attribute('data-id') for i in range(2)] == ['p1', 'p3']
    f.locator('#quick-relation').select_option('anak_perempuan')
    f.locator('#quick-count').fill('1')
    f.locator('#add-heirs-btn').click()
    expect(cards).to_have_count(3)
    assert [cards.nth(i).get_attribute('data-id') for i in range(3)] == ['p1', 'p3', 'p4']

    # Guard against >1 ayah
    f.locator('#quick-relation').select_option('ayah')
    f.locator('#quick-count').fill('2')
    f.locator('#add-heirs-btn').click()
    expect(f.locator('#err-heirs')).to_contain_text('maksimal berjumlah 1')
    expect(cards).to_have_count(3)

    # Asset & debt live summary check
    f.locator('.chip[data-preset="Rumah"]').click()
    control(f.locator('.asset-row').first, 'asset_nilai', '500000000')
    f.locator('#add-debt').click()
    control(f.locator('.debt-row').first, 'debt_nama', 'Utang bank')
    control(f.locator('.debt-row').first, 'debt_nominal', '50000000')
    control(f, 'biaya_jenazah', '10000000')
    control(f, 'kewajiban_lain_terverifikasi', '40000000')
    expect(f.locator('#estate-summary')).to_contain_text(amount(400_000_000))


def test_grandchild_parent_linking_and_review(page):
    open_page(page, 'warisan')
    f = page.locator('#warisan-form')
    control(f, 'jenis_kelamin_pewaris', 'laki_laki')
    f.locator('input[name="asset_mode"][value="simple"]').check()
    control(f, 'total_harta_sederhana', '120000000')
    control(f, 'biaya_jenazah', '0')
    control(f, 'kewajiban_lain_terverifikasi', '0')
    control(f, 'aset_milik_pewaris_terverifikasi', True)
    control(f, 'adaHartaBersama', False)
    control(f, 'adaWasiatTerverifikasi', False)
    control(f, 'kewajiban_diperiksa', True)

    # Add deceased daughter p1 and maternal-line grandchild p2
    f.locator('#quick-relation').select_option('anak_perempuan')
    f.locator('#quick-count').fill('1')
    f.locator('#add-heirs-btn').click()
    p1 = f.locator('.heir-card[data-id="p1"]')
    p1.locator('.toggle-detail').click()
    control(p1, 'heir_living', False)

    f.locator('#quick-relation').select_option('cucu_perempuan_garis_putri')
    f.locator('#quick-count').fill('1')
    f.locator('#add-heirs-btn').click()
    p2 = f.locator('.heir-card[data-id="p2"]')
    p2.locator('[name="heir_parent"]').select_option('p1')
    expect(p2).to_contain_text('Wafat sebelum pewaris')

    control(f, 'faktaSilsilahLengkap', True)
    control(f, 'ada_ahli_waris_lain', False)
    control(f, 'ada_sengketa_atau_kondisi_khusus', False)
    control(f, 'ayahHidup', False)
    control(f, 'ibuHidup', False)
    control(f, 'kakekDariAyahHidup', False)
    for cat in ('spouse', 'children', 'paternal_gc', 'full_siblings', 'paternal_siblings', 'maternal_siblings', 'grandmothers'):
        f.locator(f'[name="cat_verify_{cat}"]').select_option('verified')
    control(f, 'kebijakan_hukum', 'KHI_PASAL185_REVIEW')

    r, sent = submit(page, f.locator('[type=submit]'), 'warisan')
    assert r['status'] == 'NEEDS_EXPERT_REVIEW', r
    assert sent['ahli_waris'][1]['melalui_anak_id'] == 'p1'
    assert sent['ahli_waris'][1]['generasi'] == 2
    assert 'KasusPenggantiKHI185PerluReview' in r['penanda_kasus']
    out = page.locator('#result')
    expect(out).to_contain_text('NEEDS_EXPERT_REVIEW')
    expect(out).to_contain_text('Tidak ada pembagian final')
    expect(out).not_to_contain_text('Rp ')
    expect(page.locator('#solve')).to_have_count(0)


@pytest.mark.parametrize('case', ['A', 'B', 'C', 'D1', 'D2', 'A-mobile', 'F01', 'SIBLING_ONLY'])
def test_final(page, case):
    if case == 'SIBLING_ONLY':
        from tests.test_siblings_only_khi import sibling_case
        d = sibling_case(['saudara_kandung_laki_laki'])
        values, shares = [120], ['1']
    elif case == 'F01':
        d = core_case(['ayah', 'ibu'])
        d['fakta_kasus'].update(jumlahNenekPenerimaLayak=0,
                                kondisiNenekSudahDiverifikasi=True)
        values, shares = [60, 60], ['1/2', '1/2']
    elif case.startswith('A'):
        d = core_case(['istri', 'anak_laki_laki'])
        values, shares = [15, 105], ['1/8', '7/8']
    elif case in ('B', 'C'):
        from tests.test_tahap4 import Tahap4LiveSiblingRules as SiblingFixture
        d = SiblingFixture().sibling_case('kandung' if case == 'B' else 'seayah')
        values, shares = [60, 30, 30], ['1/2', '1/4', '1/4']
    else:
        d = balanced(('nenek_dari_ibu',) if case == 'D1' else ('nenek_dari_ibu', 'nenek_dari_ayah'))
        values = [20, 20, 60] + ([20] if case == 'D1' else [10, 10])
        shares = ['1/6', '1/6', '1/2'] + (['1/6'] if case == 'D1' else ['1/12', '1/12'])
    d['aset'][0]['nilai_rupiah'] = 120_000_000
    r, _, out, id_map = fill_unified_warisan(page, d, use_simple_estate=True)
    assert r['status'] == 'SUCCESS' and r['valid'] and r['total_distribusi'] == 120_000_000
    assert r['decisions'] and all(x['sources'] and x['decision_status'] == 'FINAL' for x in r['decisions'])
    expected = {id_map[f'p{i}']: (v * 1_000_000, shares[i]) for i, v in enumerate(values)}
    assert {p['id']: (p['nominal'], p['bagian']) for p in r['pembagian_individual']} == expected
    if case.startswith('D'):
        assert [g['bagian_total'] for g in r['pembagian']] == ['1/3', '1/2', '1/6']
    for pid, (value, fraction) in expected.items():
        row = out.locator('tr').filter(has_text=pid)
        expect(row).to_contain_text(fraction)
        expect(row).to_contain_text(amount(value))
    expect(out).not_to_contain_text('belum ada hak final')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def test_only_grandchild_receives_final_nominal_and_parent_remains_recorded(page):
    from tests.test_only_grandchild_khi import only_grandchild
    d = only_grandchild()
    d['ahli_waris'] = [d['ahli_waris'][1], d['ahli_waris'][0]]
    result, _, out, id_map = fill_unified_warisan(page, d, use_simple_estate=True)
    assert result['status'] == 'SUCCESS', result
    assert result['pembagian_individual'][0]['id'] == id_map['p0']
    assert result['pembagian_individual'][0]['nominal'] == 120_000_000
    assert result['kandidat'][0]['status_data'] == 'WAFAT_SEBELUM_PEWARIS'
    expect(out).to_contain_text('Rp 120.000.000')
    expect(out.locator('tr').filter(has_text=id_map['p1'])).to_contain_text('Wafat sebelum pewaris')


def test_grandchild_blocked_by_living_father_returns_success(page):
    from tests.test_grandchild_blocked_by_son import son_and_grandchildren
    d = son_and_grandchildren(('anak_laki_laki',), ('cucu_laki_laki_garis_putra',))
    result, _, out, id_map = fill_unified_warisan(page, d, use_simple_estate=True)
    assert result['status'] == 'SUCCESS', result
    assert result['pembagian_individual'][0]['id'] == id_map['p0']
    assert result['pembagian_individual'][0]['nominal'] == 120_000_000
    assert result['ahli_waris_terhalang'][0]['ids'] == [id_map['gc0']]
    assert result['ahli_waris_terhalang'][0]['nominal'] == 0
    expect(out).to_contain_text('Anggota Keluarga Terhalang')
    expect(out.locator('tr').filter(has_text=id_map['gc0'])).to_contain_text('Rp 0')


@pytest.mark.parametrize('case,status', [
    ('F04', 'NEEDS_EXPERT_REVIEW'), ('F05', 'NEEDS_EXPERT_REVIEW'),
    ('count', 'INFERENCE_CONFLICT'), ('deceased', 'NEEDS_EXPERT_REVIEW'), ('unknown', 'INCOMPLETE_DATA'),
    ('outside', 'OUT_OF_SCOPE'), ('policy', 'NEEDS_EXPERT_REVIEW'), ('empty-estate', 'NO_DISTRIBUTABLE_ESTATE')])
def test_nonfinal(page, case, status):
    d = core_case({'F01': ['ayah', 'ibu'], 'F04': ['ayah', 'anak_perempuan'],
                   'F05': ['istri', 'anak_perempuan']}.get(case, ['istri', 'anak_laki_laki']))
    person = d['ahli_waris'][1]
    omit = ()
    if case == 'count':
        d['fakta_kasus']['jumlahAnak'] = 0
    if case == 'deceased':
        person['hidup_saat_pewaris_wafat'] = False
        d['fakta_kasus'].update(jumlahAnakLakiLaki=0, jumlahAnak=0)
    if case == 'unknown':
        del d['fakta_kasus']['jumlahSaudaraSeibuTotal']
        omit = ('jumlahSaudaraSeibuTotal',)
    if case == 'outside':
        d['ada_ahli_waris_lain'] = True
    if case == 'policy':
        d['kebijakan_hukum'] = 'SUNNI_KLASIK_REVIEW'
    if case == 'empty-estate':
        d['aset'][0]['nilai_rupiah'] = 0
    r, _, out, _ = fill_unified_warisan(page, d, use_simple_estate=True, omit_facts=omit)
    assert r['status'] == status, r
    assert 'pembagian' not in r and 'pembagian_individual' not in r
    if status == 'INCOMPLETE_DATA':
        expect(out).to_contain_text('Data keluarga belum lengkap')
        expect(out.locator('.jump-btn').first).to_be_visible()
    else:
        expect(out).to_contain_text('Tidak ada pembagian final')
    expect(out).not_to_contain_text('Rp ')
    expect(page.locator('#solve')).to_have_count(0)
    if case in ('count', 'unknown', 'outside'):
        res = page.request.post('/api/csp/distribusi-aset', data={'warisan': d, 'residual':
            {'kewajiban_selesai': True, 'aset': d['aset']}})
        assert res.ok and res.json()['status'] == status and 'alokasi' not in res.json()


def test_no_academic_simulation_policy(page):
    open_page(page, 'warisan')
    assert 'SIMULASI_AKADEMIK' not in page.locator('#kebijakan_hukum').locator('option').evaluate_all(
        'options => options.map(option => option.value)')


@pytest.mark.parametrize('case', ['empty', 'negative-asset', 'text-asset', 'duplicate-asset'])
def test_validation(page, case):
    open_page(page, 'warisan')
    f = page.locator('#warisan-form')
    posts = []
    page.on('request', lambda req: posts.append(req.url) if req.method == 'POST' else None)
    if case != 'empty':
        f.locator('#demo-case').click()
    if case == 'negative-asset':
        control(f.locator('.asset-row').first, 'asset_nilai', '-1')
    elif case == 'text-asset':
        control(f.locator('.asset-row').first, 'asset_nilai', 'abc')
    elif case == 'duplicate-asset':
        control(f.locator('.asset-row').nth(1), 'asset_nama', 'Rumah')
    f.locator('[type=submit]').click()
    if case == 'empty':
        expect(f.locator('#err-jenis_kelamin_pewaris')).to_contain_text('Pilih jenis kelamin')
    elif case == 'duplicate-asset':
        expect(f.locator('#err-assets')).to_contain_text('duplikat')
    else:
        expect(f.locator('#err-assets')).to_contain_text('integer rupiah nonnegatif')
    assert not posts
    expect(page.locator('#solve')).to_have_count(0)


@pytest.mark.parametrize('view', ['desktop', 'mobile'])
def test_csp(page, view):
    open_page(page, 'warisan')
    f = page.locator('#warisan-form')
    f.locator('#demo-case').click()
    r, facts, out, _ = (lambda res_tuple: (*res_tuple, page.locator('#result'), None))(
        submit(page, f.locator('[type=submit]'), 'warisan'))
    assert r['status'] == 'SUCCESS' and r['valid']
    expect(out).to_contain_text(amount(600_000_000))
    expect(out).to_contain_text('p1')
    expect(out).to_contain_text('p2')
    expect(page.locator('#solve')).to_be_disabled()
    page.locator('#csp-settled').check()
    c, sent = submit(page, page.locator('#solve'), 'csp/distribusi-aset')
    assert sent['warisan'] == facts and 'pembagian' not in facts
    assert sent['residual']['penerima_ids'] == ['p1', 'p2']
    assert c['status'] in ('OPTIMAL', 'FEASIBLE')
    assert [a['id'] for a in c['alokasi']] == ['p1', 'p2']
    assert [a['total'] for a in c['alokasi']] == [300_000_000, 300_000_000]
    assert all(a['uang'] >= 0 for a in c['alokasi'])
    assert sorted(b['nama'] for a in c['alokasi'] for b in a['aset']) == ['Mobil', 'Rumah']
    csp_out = page.locator('#csp-result')
    expect(csp_out).to_contain_text(c['status'])
    for a in c['alokasi']:
        expect(csp_out.locator('p').filter(has_text=a['id'])).to_contain_text(amount(a['total']))
    csp_out.scroll_into_view_if_needed()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def test_csp_with_debt_and_invalidate_final(page):
    open_page(page, 'warisan')
    f = page.locator('#warisan-form')
    f.locator('#demo-case').click()
    # Add debt 50M, adjust Uang tunai to 200M -> total 650M, net 600M
    control(f.locator('.asset-row').nth(2), 'asset_nilai', '200000000')
    f.locator('#add-debt').click()
    control(f.locator('.debt-row').first, 'debt_nama', 'Utang toko')
    control(f.locator('.debt-row').first, 'debt_nominal', '50000000')
    expect(f.locator('#estate-summary')).to_contain_text(amount(600_000_000))

    r, _ = submit(page, f.locator('[type=submit]'), 'warisan')
    assert r['status'] == 'SUCCESS' and r['harta_bersih'] == 600_000_000
    expect(page.locator('#solve')).to_be_visible()

    # Adjust residual cash to 150M after debt paid
    page.locator('#csp [name="res2"]').fill('150000000')
    page.locator('#csp-settled').check()
    c, _ = submit(page, page.locator('#solve'), 'csp/distribusi-aset')
    assert c['status'] in ('OPTIMAL', 'FEASIBLE')
    assert [a['total'] for a in c['alokasi']] == [300_000_000, 300_000_000]

    # Edit form after SUCCESS -> old nominals and CSP disappear immediately
    control(f, 'biaya_jenazah', '1000000')
    expect(page.locator('#solve')).to_have_count(0)
    expect(page.locator('#result')).not_to_contain_text('SUCCESS')
    expect(page.locator('#result')).not_to_contain_text(amount(300_000_000))


@pytest.mark.parametrize('case', ['mal', 'mal-mobile', 'trade', 'trade-mobile', 'below', 'mal-invalid', 'trade-invalid'])
def test_zakat(page, case):
    path = 'zakat-perdagangan' if case.startswith('trade') else 'zakat-mal'
    open_page(page, path)
    f = page.locator('#form')
    f.locator('#demo').click()
    if case == 'below':
        control(f.locator('.asset').first, 'nilai_rupiah', 127499999)
        control(f, 'history_min', 127499999)
        f.locator('#period').click()
    if case.endswith('invalid'):
        control(f.locator('.asset').first, 'nilai_rupiah', '-1')
    r, sent = submit(page, f.locator('[type=submit]'), path)
    out = page.locator('#result')
    expect(out).to_contain_text(r['status'])
    if case.endswith('invalid'):
        assert r['status'] == 'INVALID_INPUT' and 'nominal_zakat' not in r
        expect(out).to_contain_text(r['reasons'][0])
    else:
        due = case != 'below'
        assert r['status'] == 'SUCCESS' and r['nisab_terpenuhi'] == due and r['haul_terpenuhi'] == due
        assert r['nisab_rupiah'] == 127500000 and sent['riwayat']['catatan']
        expected = (6500000 if case.startswith('trade') else 4250000) if due else None
        assert r['nominal_zakat'] == expected
        assert r['status_kewajiban'] == ('WAJIB_DALAM_CAKUPAN' if due else 'BELUM_DAPAT_DITENTUKAN')
        expect(out).to_contain_text(r['status_kewajiban'])
        expect(out).to_contain_text('Haul: ' + ('terpenuhi' if due else 'belum terpenuhi'))
        expect(out).to_contain_text(amount(expected) if due else 'Belum dapat ditentukan')
        if case.startswith('trade'):
            assert r['total_pengurang'] == 40_000_000 and r['basis_zakat'] == 260_000_000
            for n in ('Kas', 'Stok', 'Piutang'):
                expect(out).to_contain_text(n)
    out.scroll_into_view_if_needed()
