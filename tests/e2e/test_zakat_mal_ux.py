"""Beginner-facing labels and money-only flow against the real API."""
from playwright.sync_api import expect

from tests.e2e.test_website import open_page, submit


def check_money_only_form(page):
    open_page(page, 'zakat-mal')
    form = page.locator('#form')
    expect(form.locator('[name="price"]')).to_have_attribute('aria-describedby', 'gold-price-help')
    expect(form.locator('#gold-price-help')).to_contain_text('bukan jumlah emas milik Anda')
    expect(form.locator('#gold-price-date-help')).to_contain_text('sama dengan tanggal perhitungan')
    expect(form.locator('#gold-price-source-help')).to_contain_text('tidak mengambil')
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
