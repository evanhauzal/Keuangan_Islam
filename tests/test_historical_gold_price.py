"""Historical Yahoo maxima are paired, dated, and never silently fill gaps."""
from datetime import date, datetime, timezone
from decimal import Decimal
from io import BytesIO
import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from engine import gold_price


def document(symbol, zone, days, highs):
    timestamps = [int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()) for day in days]
    return BytesIO(json.dumps({'chart': {'error': None, 'result': [{
        'meta': {'symbol': symbol, 'exchangeTimezoneName': zone},
        'timestamp': timestamps, 'indicators': {'quote': [{'high': highs}]}
    }]}}).encode())


NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)


class HistoricalGoldPriceTests(unittest.TestCase):
    def test_exchange_local_date_pairs_and_missing_weekend(self):
        def yahoo(request, timeout):
            if 'GC%3DF' in request.full_url:
                return document('GC=F', 'America/New_York',
                                ['2026-12-18T05:00:00', '2026-12-21T05:00:00'], [4000, 3100])
            return document('USDIDR=X', 'Europe/London',
                            ['2026-12-18T00:00:00', '2026-12-21T00:00:00'], [16000, 17000])

        with patch.object(gold_price, 'urlopen', side_effect=yahoo):
            result = gold_price.get_historical_gold_max(date(2026, 12, 18), date(2026, 12, 22), NOW)
        self.assertEqual(result['tanggal_maksimum'], '2026-12-18')
        self.assertEqual(result['jumlah_hari_berpasangan'], 2)
        self.assertEqual(result['tanggal_tanpa_pasangan'],
                         ['2026-12-19', '2026-12-20', '2026-12-22'])
        self.assertEqual(Decimal(result['harga_maksimum_indikatif']),
                         (Decimal(4000) * Decimal(16000) / gold_price.TROY_OUNCE_GRAMS).quantize(Decimal('0.01')))
        self.assertEqual(result['waktu_emas'], '2026-12-18T05:00:00+00:00')

    def test_wrong_symbol_nonpositive_and_outage_are_unavailable(self):
        for fake in (document('OTHER', 'America/New_York', ['2026-12-21T05:00:00'], [3000]),
                     document('GC=F', 'America/New_York', ['2026-12-21T05:00:00'], [0])):
            with self.subTest(fake=fake.getvalue()[:80]):
                with patch.object(gold_price, 'urlopen', return_value=fake):
                    with self.assertRaises(gold_price.GoldPriceUnavailable):
                        gold_price.get_historical_gold_max(date(2026, 12, 21), date(2026, 12, 21), NOW)
        with patch.object(gold_price, 'urlopen', side_effect=TimeoutError('offline')):
            with self.assertRaises(gold_price.GoldPriceUnavailable):
                gold_price.get_historical_gold_max(date(2026, 12, 21), date(2026, 12, 21), NOW)

    def test_partial_fx_and_daylight_saving_do_not_create_a_missing_price(self):
        def yahoo(request, timeout):
            if 'GC%3DF' in request.full_url:
                return document('GC=F', 'America/New_York',
                                ['2026-07-01T04:00:00', '2026-07-02T04:00:00'], [3000, 3100])
            return document('USDIDR=X', 'Europe/London',
                            ['2026-06-30T23:00:00', '2026-07-02T00:00:00'], [16000, None])

        with patch.object(gold_price, 'urlopen', side_effect=yahoo):
            result = gold_price.get_historical_gold_max(date(2026, 7, 1), date(2026, 7, 2), NOW)
        # 23:00 UTC on June 30 is July 1 in London's daylight-saving zone.
        self.assertEqual(result['tanggal_maksimum'], '2026-07-01')
        self.assertEqual(result['tanggal_tanpa_pasangan'], ['2026-07-02'])

    def test_no_pair_and_invalid_period_never_return_nominal(self):
        with patch.object(gold_price, '_historical_highs', side_effect=[
                {date(2026, 12, 19): (3000, 'stamp')},
                {date(2026, 12, 20): (16000, 'stamp')} ]):
            with self.assertRaises(gold_price.GoldPriceUnavailable):
                gold_price.get_historical_gold_max(date(2026, 12, 19), date(2026, 12, 20), NOW)
        for start, end in ((date(2026, 12, 23), date(2026, 12, 23)),
                           (date(2026, 12, 22), date(2026, 12, 21)),
                           (date(2024, 1, 1), date(2026, 12, 21))):
            with self.assertRaises(ValueError):
                gold_price.get_historical_gold_max(start, end, NOW)

    def test_api_statuses_and_no_haul_payload(self):
        client = TestClient(app)
        with patch('backend.main.get_historical_gold_max', return_value={'harga_maksimum_indikatif': '2000000'}):
            result = client.get('/api/harga-emas/historis?mulai=2026-01-01&akhir=2026-12-21').json()
        self.assertEqual(result['status'], 'SUCCESS')
        self.assertNotIn('riwayat', result)
        self.assertEqual(client.get('/api/harga-emas/historis?mulai=2026-12-22&akhir=2026-12-21').json()['status'], 'INVALID_INPUT')
        with patch('backend.main.get_historical_gold_max', side_effect=gold_price.GoldPriceUnavailable('offline')):
            self.assertEqual(client.get('/api/harga-emas/historis?mulai=2026-01-01&akhir=2026-12-21').json()['status'], 'PRICE_UNAVAILABLE')


if __name__ == '__main__':
    unittest.main()
