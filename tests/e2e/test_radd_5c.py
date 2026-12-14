"""Live browser evidence for the explicit jumhur profile on the unified form."""
from playwright.sync_api import expect
from tests.e2e.test_website import fill_unified_warisan, amount
from tests.test_tahap5c import fixture


def test_jumhur_f05_browser(page):
    d = fixture()
    r, sent, out, ids = fill_unified_warisan(page, d)
    assert sent['kebijakan_hukum'] == 'SUNNI_JUMHUR_RADD'
    assert r['status'] == 'SUCCESS' and r['metode_pembagian'] == 'radd'
    assert {p['id']: (p['bagian'], p['nominal']) for p in r['pembagian_individual']} == {
        ids['p0']: ('1/8', 15_000_000), ids['p1']: ('7/8', 105_000_000)}
    expect(out).to_contain_text(amount(15_000_000))
    expect(out).to_contain_text(amount(105_000_000))
    assert any(x['eligibility'] == 'EXCLUDED_FROM_RADD' for x in r['decisions'])


def test_jumhur_f05_mobile_browser(page):
    test_jumhur_f05_browser(page)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def test_khi_f05_still_review_browser(page):
    d = fixture()
    d['kebijakan_hukum'] = 'KHI_REVIEW'
    r, _, out, _ = fill_unified_warisan(page, d)
    assert r['status'] == 'NEEDS_EXPERT_REVIEW' and 'pembagian' not in r
    expect(out).to_contain_text('Tidak ada pembagian final')
    expect(page.locator('#solve')).to_have_count(0)


def test_missing_premise_jumhur_review_browser(page):
    d = fixture()
    d['fakta_kasus']['kondisiNenekSudahDiverifikasi'] = False
    r, _, out, _ = fill_unified_warisan(page, d)
    assert r['status'] != 'SUCCESS' and 'pembagian' not in r
    expect(out).to_contain_text('Tidak ada pembagian final')
    expect(page.locator('#solve')).to_have_count(0)
