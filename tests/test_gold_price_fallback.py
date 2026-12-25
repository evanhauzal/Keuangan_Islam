"""Yahoo chart fallback uses real timestamped data, never a fabricated quote."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import BytesIO
import json
import unittest
from unittest.mock import patch

from engine import gold_price


NOW = datetime(2026, 12, 22, 10, tzinfo=timezone.utc)


def chart(symbol, value, age=timedelta(hours=1)):
    timestamp = int((NOW - age).timestamp())
    return BytesIO(json.dumps({'chart': {'result': [{'meta': {'symbol': symbol},
        'timestamp': [timestamp - 3600, timestamp],
        'indicators': {'quote': [{'close': [None, value]}]}}], 'error': None}}).encode())


class YahooChartFallbackTests(unittest.TestCase):
    def setUp(self):
        gold_price._cached = None

    def test_real_chart_fallback_preserves_source_timestamp_and_conversion(self):
        calls=[]

        def response(request, timeout):
            symbol = 'GC=F' if 'GC%3DF' in request.full_url else 'USDIDR=X'
            calls.append((symbol, timeout))
            return chart(symbol, 3000 if symbol == 'GC=F' else 16000)

        with patch.object(gold_price.yf, 'Ticker', side_effect=TimeoutError('crumb timed out')), \
             patch.object(gold_price, 'urlopen', side_effect=response):
            result=gold_price.get_gold_price(NOW)
        self.assertEqual(calls, [('GC=F', 8), ('USDIDR=X', 8)])
        self.assertEqual(Decimal(result['harga_emas_per_gram']),
            (Decimal(3000)*Decimal(16000)/gold_price.TROY_OUNCE_GRAMS).quantize(Decimal('0.01')))
        self.assertEqual(result['sumber_harga_emas'],
            'Yahoo Finance GC=F dan USDIDR=X (acuan indikatif)')
        self.assertEqual(datetime.fromisoformat(result['waktu_emas']), NOW-timedelta(hours=1))

    def test_fallback_rejects_stale_wrong_symbol_and_missing_price(self):
        for output in (chart('GC=F',3000, timedelta(days=3)),
                       chart('OTHER',3000), chart('GC=F',None)):
            with self.subTest(output=output.getvalue()[:60]):
                gold_price._cached=None
                with patch.object(gold_price.yf, 'Ticker', side_effect=TimeoutError('crumb')), \
                     patch.object(gold_price, 'urlopen', return_value=output):
                    with self.assertRaises(gold_price.GoldPriceUnavailable):
                        gold_price.get_gold_price(NOW)

    def test_both_sources_unavailable_never_create_nominal(self):
        with patch.object(gold_price.yf, 'Ticker', side_effect=TimeoutError('crumb')), \
             patch.object(gold_price, 'urlopen', side_effect=TimeoutError('chart')):
            with self.assertRaises(gold_price.GoldPriceUnavailable):
                gold_price.get_gold_price(NOW)
            self.assertIsNone(gold_price._cached)


if __name__ == '__main__':
    unittest.main()
