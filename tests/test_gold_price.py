"""Yahoo gold/FX benchmark, fail-closed behavior, and API anti-spoofing."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import unittest
from unittest.mock import Mock, patch

import pandas as pd
from fastapi.testclient import TestClient

from backend.main import app
from engine import gold_price


NOW = datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc)


def quote(today='2026-12-21'):
    return {'harga_emas_per_gram': '1500000.00', 'tanggal_harga_emas': today,
            'tanggal_perhitungan': today, 'sumber_harga_emas': 'Yahoo Finance GC=F dan USDIDR=X',
            'waktu_emas': NOW.isoformat(), 'waktu_kurs': NOW.isoformat(),
            'simbol_emas': 'GC=F', 'simbol_kurs': 'USDIDR=X', 'keterangan': 'Acuan, bukan harga ritel.'}


class GoldPriceTests(unittest.TestCase):
    def setUp(self):
        gold_price._cached = None

    def test_conversion_uses_two_fresh_timestamps_and_short_cache(self):
        calls = []

        def ticker(symbol):
            calls.append(symbol)
            value = 3000.0 if symbol == 'GC=F' else 16000.0
            frame = pd.DataFrame({'Close': [value]}, index=pd.DatetimeIndex([NOW - timedelta(hours=1)]))
            return Mock(history=Mock(return_value=frame))

        with patch.object(gold_price.yf, 'Ticker', side_effect=ticker):
            result = gold_price.get_gold_price(NOW)
            self.assertEqual(calls, ['GC=F', 'USDIDR=X'])
            expected = (Decimal('3000') * Decimal('16000') /
                        Decimal('31.1034768')).quantize(Decimal('0.01'))
            self.assertEqual(Decimal(result['harga_emas_per_gram']), expected)
            self.assertEqual(result['tanggal_harga_emas'], '2026-12-21')
            result['harga_emas_per_gram'] = '1'  # A caller cannot mutate the cache.
            self.assertEqual(Decimal(gold_price.get_gold_price(NOW)['harga_emas_per_gram']), expected)
            self.assertEqual(len(calls), 2)

    def test_missing_invalid_or_stale_quotes_never_create_a_price(self):
        # Both independent Yahoo paths fail; never fall back to an invented price.
        with patch.object(gold_price, '_latest_chart', side_effect=ValueError('chart unavailable')):
            for close, observed in ((float('nan'), NOW), (0, NOW), (3000, NOW - timedelta(days=3))):
                with self.subTest(close=close, observed=observed):
                    frame = pd.DataFrame({'Close': [close]}, index=pd.DatetimeIndex([observed]))
                    with patch.object(gold_price.yf, 'Ticker', return_value=Mock(
                            history=Mock(return_value=frame))):
                        with self.assertRaises(gold_price.GoldPriceUnavailable):
                            gold_price.get_gold_price(NOW)
            with patch.object(gold_price.yf, 'Ticker', side_effect=OSError('offline')):
                with self.assertRaises(gold_price.GoldPriceUnavailable):
                    gold_price.get_gold_price(NOW)

    def test_midnight_jakarta_invalidates_cache_even_before_five_minutes(self):
        before = datetime(2026, 12, 21, 16, 59, tzinfo=timezone.utc)
        after = before + timedelta(minutes=2)
        calls = []

        def latest(symbol, now):
            calls.append(symbol)
            return Decimal('3000') if symbol == 'GC=F' else Decimal('16000'), before

        with patch.object(gold_price, '_latest', side_effect=latest):
            self.assertEqual(gold_price.get_gold_price(before)['tanggal_perhitungan'], '2026-12-21')
            self.assertEqual(gold_price.get_gold_price(after)['tanggal_perhitungan'], '2026-12-22')
            self.assertEqual(len(calls), 4)

    def test_cache_expires_and_stale_quote_cannot_be_reused(self):
        with patch.object(gold_price, '_latest', return_value=(Decimal('3000'), NOW)) as latest, \
             patch.object(gold_price, 'monotonic', side_effect=[0, 301]):
            gold_price.get_gold_price(NOW)
            with patch.object(gold_price, '_latest', side_effect=gold_price.GoldPriceUnavailable('offline')):
                with self.assertRaises(gold_price.GoldPriceUnavailable):
                    gold_price.get_gold_price(NOW + timedelta(minutes=6))
            self.assertEqual(latest.call_count, 2)

    def test_quote_age_is_checked_even_if_cache_time_has_not_expired(self):
        with patch.object(gold_price, '_latest', return_value=(Decimal('3000'), NOW)), \
             patch.object(gold_price, 'monotonic', side_effect=[0, 1]):
            gold_price.get_gold_price(NOW)
            with patch.object(gold_price, '_latest', side_effect=gold_price.GoldPriceUnavailable('stale')):
                with self.assertRaises(gold_price.GoldPriceUnavailable):
                    gold_price.get_gold_price(NOW + timedelta(hours=25))


class GoldPriceAPITests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_preview_and_both_zakat_endpoints_override_spoofed_prices(self):
        captured = []

        def calculate(payload):
            captured.append(payload)
            return {'status': 'SUCCESS', 'harga_emas_per_gram': payload['harga_emas_per_gram']}

        with patch('backend.main.get_gold_price', return_value=quote()), \
             patch('backend.main.calculate_zakat_mal', side_effect=calculate), \
             patch('backend.main.calculate_zakat_perdagangan', side_effect=calculate):
            self.assertEqual(self.client.get('/api/harga-emas').json()['harga_emas_per_gram'], '1500000.00')
            for kind in ('zakat-mal', 'zakat-perdagangan'):
                payload = {'tanggal_perhitungan': '2026-12-21', 'harga_otomatis': True,
                           'harga_emas_per_gram': '1', 'tanggal_harga_emas': '1999-01-01',
                           'sumber_harga_emas': 'sumber palsu',
                           'riwayat': {'catatan': [{'tanggal': '2025-12-21',
                                                   'maksimum_harga_emas': '1400000'}]}}
                result = self.client.post('/api/' + kind, json=payload).json()
                self.assertEqual(result['harga_emas_per_gram'], '1500000.00')
                self.assertEqual(result['acuan_harga_emas']['simbol_emas'], 'GC=F')
                self.assertEqual(captured[-1]['tanggal_harga_emas'], '2026-12-21')
                self.assertEqual(captured[-1]['sumber_harga_emas'], quote()['sumber_harga_emas'])
                self.assertEqual(captured[-1]['riwayat']['catatan'][0]['maksimum_harga_emas'], '1400000')
            self.assertEqual(len(captured), 2)

    def test_unavailable_or_different_date_does_not_call_calculation(self):
        with patch('backend.main.get_gold_price', side_effect=gold_price.GoldPriceUnavailable('offline')):
            result = self.client.get('/api/harga-emas').json()
            self.assertEqual(result['status'], 'PRICE_UNAVAILABLE')
            for kind in ('zakat-mal', 'zakat-perdagangan'):
                result = self.client.post('/api/' + kind, json={
                    'tanggal_perhitungan': '2026-12-21', 'harga_otomatis': True}).json()
                self.assertEqual(result['status'], 'PRICE_UNAVAILABLE')
                self.assertNotIn('nominal_zakat', result)
        with patch('backend.main.get_gold_price', return_value=quote()), \
             patch('backend.main.calculate_zakat_mal') as calculate:
            result = self.client.post('/api/zakat-mal', json={
                'tanggal_perhitungan': '2026-12-20', 'harga_otomatis': True}).json()
            self.assertEqual(result['status'], 'OUT_OF_SCOPE')
            calculate.assert_not_called()


if __name__ == '__main__':
    unittest.main()
