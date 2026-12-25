"""Beginner-facing labels and money-only flow against the real API."""
import pytest
from playwright.sync_api import expect

from tests.e2e.test_website import open_page, submit


def check_money_only_form(page):
    open_page(page, 'zakat-mal')
    form = page.locator('#form')
    expect(form.locator('[name="price"]')).to_have_count(0)
    expect(form.locator('[name="date"]')).to_have_attribute('readonly', '')
    expect(form.locator('#refresh-gold-price')).to_be_visible()
    expect(form).to_contain_text('Tidak punya emas?')
    expect(form).to_contain_text('Jangan menganggap dua tanggal saja cukup')
    expect(form.locator('[name="history_min"]').locator('xpath=..')).to_contain_text('terendah selama periode (Rp)')
    form.locator('[name="history_unit"]').select_option('gram_emas_murni')
    expect(form.locator('[name="history_min"]').locator('xpath=..')).to_contain_text('terendah selama periode (gram)')
    row = form.locator('.asset').first
    expect(row.locator('[name="jenis"]')).to_have_value('uang')
    assert row.locator('[name="jenis"] option').all_text_contents() == [
        'Uang / tabungan', 'Emas simpanan', 'Barang dipakai pribadi']
    assert row.locator('[name="tujuan"] option').all_text_contents() == ['Simpanan']
    expect(row.locator('[name="tanggal_mulai_milik"]')).to_be_visible()
    expect(row).to_contain_text('bukan awal haul')
    expect(row.locator('[name="nilai_rupiah"]')).to_be_visible()
    expect(row.locator('[name="berat_emas_gram"]')).to_be_hidden()
    expect(row.locator('[name="kadar_emas"]')).to_be_hidden()
    row.locator('[name="jenis"]').select_option('emas')
    expect(row.locator('[name="berat_emas_gram"]')).to_be_visible()
    expect(row.locator('[name="kadar_emas"]')).to_be_visible()
    expect(row.locator('[name="nilai_rupiah"]')).to_be_hidden()
    row.locator('[name="jenis"]').select_option('barang')
    assert row.locator('[name="tujuan"] option').all_text_contents() == ['Dipakai pribadi']
    expect(row.locator('[name="tanggal_mulai_milik"]')).to_be_hidden()
    expect(row.locator('[name="nilai_rupiah"]')).to_be_visible()
    row.locator('[name="jenis"]').select_option('uang')
    assert row.locator('[name="tujuan"] option').all_text_contents() == ['Simpanan']
    form.locator('#demo').click()
    expect(form.locator('[name="history_min"]').locator('xpath=..')).to_contain_text('terendah selama periode (Rp)')
    response, sent = submit(page, form.locator('[type=submit]'), 'zakat-mal')
    assert response['status'] == 'SUCCESS'
    assert sent['harga_emas_per_gram'] == '1500000'
    assert all(asset['jenis'] != 'emas' for asset in sent['aset'])
    expect(page.locator('#haul-start-explanation')).to_contain_text('Awal periode nisab berkelanjutan')
    expect(page.locator('#haul-start-explanation')).to_contain_text('2025-11-01')


def test_money_only_nisab_guide(page):
    check_money_only_form(page)


def test_money_only_nisab_guide_mobile(page):
    check_money_only_form(page)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def test_ownership_after_combined_history_refuses_nominal(page):
    open_page(page, 'zakat-mal')
    form = page.locator('#form')
    form.locator('#demo').click()
    form.locator('.asset [name="tanggal_mulai_milik"]').fill('2026-01-01')
    response, _ = submit(page, form.locator('[type=submit]'), 'zakat-mal')
    assert response['status'] == 'INCOMPLETE_DATA'
    assert 'nominal_zakat' not in response
    expect(page.locator('#result')).to_contain_text('setelah awal riwayat gabungan')


@pytest.mark.parametrize('path', ['zakat-mal', 'zakat-perdagangan'])
def test_real_quote_preview_and_refresh(page, path):
    with page.expect_response(lambda r: r.url.endswith('/api/harga-emas'), timeout=30000) as received:
        open_page(page, path)
    quote = received.value.json()
    form = page.locator('#form')
    expect(form.locator('[name="price"]')).to_have_count(0)
    expect(form.locator('#refresh-gold-price')).to_be_visible()
    if quote['status'] == 'SUCCESS':
        expect(form.locator('[name="date"]')).to_have_value(quote['tanggal_perhitungan'])
        expect(form.locator('#gold-price-status')).to_contain_text('Yahoo Finance')
        expect(form.locator('#gold-price-status')).to_contain_text('bukan harga emas batangan ritel')
    else:
        assert quote['status'] == 'PRICE_UNAVAILABLE'
        expect(form.locator('#gold-price-status')).to_contain_text('tidak tersedia')
        expect(form.locator('[name="date"]')).to_be_empty()
    with page.expect_response(lambda r: r.url.endswith('/api/harga-emas'), timeout=30000) as refreshed:
        form.locator('#refresh-gold-price').click()
    assert refreshed.value.json()['status'] in ('SUCCESS', 'PRICE_UNAVAILABLE')


def test_live_quote_shown_and_browser_does_not_send_price_or_source(page):
    with page.expect_response(lambda r: r.url.endswith('/api/harga-emas'), timeout=30000) as received:
        open_page(page, 'zakat-mal')
    quote = received.value.json()
    assert quote['status'] == 'SUCCESS', quote
    form = page.locator('#form')
    expect(form.locator('#gold-price-status')).to_contain_text('Yahoo Finance GC=F dan USDIDR=X')
    expect(form.locator('#gold-price-status')).to_contain_text('bukan harga emas batangan ritel')
    expect(form.locator('[name="date"]')).to_have_value(quote['tanggal_perhitungan'])
    row = form.locator('.asset').first
    row.locator('[name="nama"]').fill('Tabungan')
    row.locator('[name="nilai_rupiah"]').fill('170000000')
    row.locator('[name="kepemilikan_penuh"]').check()
    response, sent = submit(page, form.locator('[type=submit]'), 'zakat-mal')
    assert response['status'] == 'INCOMPLETE_DATA', response  # no verified haul history
    assert sent['harga_otomatis'] is True
    assert sent['tanggal_perhitungan'] == quote['tanggal_perhitungan']
    assert 'harga_emas_per_gram' not in sent
    assert 'sumber_harga_emas' not in sent
    assert 'tanggal_harga_emas' not in sent


def test_confirmed_period_is_sent_without_preview_button(page):
    open_page(page, 'zakat-mal')
    form = page.locator('#form')
    form.locator('#demo').click()
    # Editing the example invalidates both the old preview and confirmation.
    form.locator('[name="history_max"]').fill('1600000')
    expect(form.locator('[name="history_confirm"]')).not_to_be_checked()
    response, unconfirmed = submit(page, form.locator('[type=submit]'), 'zakat-mal')
    assert 'riwayat' not in unconfirmed
    assert response['status'] == 'INCOMPLETE_DATA'
    form.locator('[name="history_confirm"]').check()
    result, confirmed = submit(page, form.locator('[type=submit]'), 'zakat-mal')
    assert result['status'] == 'SUCCESS', result
    assert confirmed['riwayat']['jenis_bukti'] == 'minimum_harian_terverifikasi'
    assert confirmed['riwayat']['unit'] == 'rupiah'
    assert confirmed['riwayat']['catatan'][0]['maksimum_harga_emas'] == '1600000'
    assert len(confirmed['riwayat']['catatan']) > 365
    expect(form.locator('#history-status')).to_contain_text('hari dimuat')


def test_historical_yahoo_suggestion_never_silently_certifies_haul(page):
    open_page(page, 'zakat-mal')
    form = page.locator('#form')
    form.locator('#demo').click()
    form.locator('[name="history_start"]').fill('2026-12-18')
    form.locator('[name="history_end"]').fill('2026-12-22')
    with page.expect_response(lambda r: '/api/harga-emas/historis?' in r.url) as received:
        form.locator('#fetch-history-price').click()
    quote = received.value.json()
    assert quote['status'] == 'SUCCESS', quote
    assert quote['jumlah_hari_tanpa_pasangan'] > 0
    expect(form.locator('#historical-quote')).to_contain_text('hari tanpa pasangan')
    expect(form.locator('[name="history_confirm"]')).not_to_be_checked()
    form.locator('#use-history-price').click()
    expect(form.locator('[name="history_max"]')).to_have_value(quote['harga_maksimum_indikatif'])
    expect(form.locator('[name="history_confirm"]')).not_to_be_checked()
    form.locator('[name="history_confirm"]').check()
    form.locator('[type=submit]').click()
    expect(page.locator('#result')).to_contain_text('Verifikasi hari tanpa kutipan')
    form.locator('#verify-history-price').check()
    # Short periods cannot prove a full Hijri year, even with Yahoo price data.
    response, sent = submit(page, form.locator('[type=submit]'), 'zakat-mal')
    assert len(sent['riwayat']['catatan']) == 5
    assert response['status'] != 'SUCCESS'
