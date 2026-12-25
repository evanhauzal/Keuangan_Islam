"""Indicative gold benchmark from Yahoo Finance, never a local retail quote.

GC=F is USD per troy ounce of gold futures; USDIDR=X is rupiah per USD.
Neither is a verified price for an Indonesian gold bar or past haul history.
"""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import logging
from threading import Lock
from time import monotonic
from urllib.parse import quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import yfinance as yf


JAKARTA = ZoneInfo('Asia/Jakarta')
TROY_OUNCE_GRAMS = Decimal('31.1034768')
MAX_QUOTE_AGE = timedelta(hours=24)
CACHE_SECONDS = 300
_lock = Lock()
_cached = None
_logger = logging.getLogger(__name__)


class GoldPriceUnavailable(Exception):
    pass


def _valid_quote(raw, observed, now):
    price = Decimal(str(raw))
    if not price.is_finite() or price <= 0 or observed.tzinfo is None:
        raise ValueError('Harga atau waktu kutipan tidak sah')
    observed = observed.astimezone(timezone.utc)
    if observed > now + timedelta(minutes=5) or now - observed > MAX_QUOTE_AGE:
        raise ValueError('Kutipan terakhir sudah kedaluwarsa')
    return price, observed


def _latest_chart(symbol, now):
    """Read Yahoo's public chart JSON when yfinance's cookie/crumb path fails."""
    url = f'https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol, safe="")}?interval=1h&range=5d'
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    with urlopen(request, timeout=8) as response:
        document = json.load(response)
    chart = document['chart']
    if chart.get('error') is not None:
        raise ValueError('Yahoo chart mengembalikan error')
    result = chart['result'][0]
    if result['meta']['symbol'] != symbol:
        raise ValueError('Simbol kutipan Yahoo tidak cocok')
    timestamps = result['timestamp']
    closes = result['indicators']['quote'][0]['close']
    if len(timestamps) != len(closes):
        raise ValueError('Timestamp dan harga Yahoo tidak cocok')
    for timestamp, close in reversed(list(zip(timestamps, closes))):
        if close is not None:
            return _valid_quote(close, datetime.fromtimestamp(timestamp, timezone.utc), now)
    raise ValueError('Yahoo chart tidak mempunyai harga penutupan')


def _latest(symbol, now):
    try:
        data = yf.Ticker(symbol).history(
            period='5d', interval='1h', auto_adjust=False, timeout=8, raise_errors=True)
        closes = data['Close'].dropna()
        if closes.empty:
            raise ValueError('Tidak ada penutupan harga')
        return _valid_quote(closes.iloc[-1], closes.index[-1].to_pydatetime(), now)
    except Exception as exc:
        _logger.warning('yfinance %s gagal (%s); mencoba Yahoo chart langsung.', symbol, type(exc).__name__)
        _logger.debug('Detail kegagalan yfinance %s', symbol, exc_info=True)
        try:
            return _latest_chart(symbol, now)
        except Exception as chart_exc:
            _logger.warning('Yahoo chart %s gagal (%s).', symbol, type(chart_exc).__name__)
            _logger.debug('Detail kegagalan Yahoo chart %s', symbol, exc_info=True)
            raise GoldPriceUnavailable(f'Harga {symbol} tidak tersedia dari Yahoo Finance atau kutipannya tidak segar.') from chart_exc


def get_gold_price(now=None):
    """Return a fresh, provenance-rich snapshot, or fail without a fake fallback."""
    global _cached
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError('Waktu harus memiliki zona waktu')
    now = now.astimezone(timezone.utc)
    today = now.astimezone(JAKARTA).date().isoformat()
    with _lock:
        if _cached is not None:
            result, fetched = _cached
            gold_time = datetime.fromisoformat(result['waktu_emas'])
            fx_time = datetime.fromisoformat(result['waktu_kurs'])
            if (monotonic() - fetched < CACHE_SECONDS and result['tanggal_perhitungan'] == today
                    and all(t <= now + timedelta(minutes=5) and now - t <= MAX_QUOTE_AGE
                            for t in (gold_time, fx_time))):
                return dict(result)
        gold, gold_time = _latest('GC=F', now)
        exchange, fx_time = _latest('USDIDR=X', now)
        converted = (gold * exchange / TROY_OUNCE_GRAMS).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP)
        if converted <= 0 or not converted.is_finite():
            raise GoldPriceUnavailable('Konversi harga emas tidak valid.')
        result = {
            'harga_emas_per_gram': format(converted, 'f'),
            'tanggal_harga_emas': today,
            'tanggal_perhitungan': today,
            'sumber_harga_emas': 'Yahoo Finance GC=F dan USDIDR=X (acuan indikatif)',
            'waktu_emas': gold_time.isoformat(),
            'waktu_kurs': fx_time.isoformat(),
            'simbol_emas': 'GC=F',
            'simbol_kurs': 'USDIDR=X',
            'keterangan': ('Emas berjangka USD/troy ounce × kurs IDR/USD ÷ 31.1034768; '
                           'bukan harga emas batangan ritel Indonesia dan bukan bukti harga historis haul.'),
        }
        _cached = (result, monotonic())
        return dict(result)


def _historical_highs(symbol, start, end):
    """Daily exchange-local bars; never forward-fill weekends or missing quotes."""
    from zoneinfo import ZoneInfo
    # Include margin for exchange time zones, then filter by the exchange's date.
    first = int(datetime.combine(start - timedelta(days=2), time.min, timezone.utc).timestamp())
    last = int(datetime.combine(end + timedelta(days=3), time.min, timezone.utc).timestamp())
    url = (f'https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol, safe="")}'
           f'?period1={first}&period2={last}&interval=1d')
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    with urlopen(request, timeout=12) as response:
        chart = json.load(response)['chart']
    if chart.get('error') is not None:
        raise ValueError('Yahoo chart mengembalikan error')
    result = chart['result'][0]
    if result['meta']['symbol'] != symbol:
        raise ValueError('Simbol riwayat Yahoo tidak cocok')
    zone = ZoneInfo(result['meta']['exchangeTimezoneName'])
    stamps = result['timestamp']
    highs = result['indicators']['quote'][0]['high']
    if not isinstance(stamps, list) or len(stamps) != len(highs):
        raise ValueError('Riwayat harga tidak lengkap')
    values = {}
    for stamp, raw in zip(stamps, highs):
        observed = datetime.fromtimestamp(stamp, timezone.utc)
        day = observed.astimezone(zone).date()
        if not start <= day <= end or raw is None:
            continue
        price = Decimal(str(raw))
        if not price.is_finite() or price <= 0 or day in values:
            raise ValueError('Harga/tanggal riwayat Yahoo tidak sah')
        values[day] = (price, observed.isoformat())
    return values


def get_historical_gold_max(start, end, now=None):
    """Indicative upper bound on dates with BOTH Yahoo daily bars, not haul evidence.

    Multiplying the two intraday highs of a calendar date is conservative, but
    does NOT represent a simultaneous traded quote or a retail Indonesian price.
    """
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or not isinstance(start, date) or not isinstance(end, date):
        raise ValueError('Tanggal dan waktu tidak sah')
    today = now.astimezone(JAKARTA).date()
    if start > end or end > today or (end - start).days > 730:
        raise ValueError('Periode harus valid, tidak di masa depan, dan maksimal 731 hari')
    try:
        gold = _historical_highs('GC=F', start, end)
        exchange = _historical_highs('USDIDR=X', start, end)
    except Exception as exc:
        raise GoldPriceUnavailable('Riwayat Yahoo Finance tidak tersedia atau tidak valid.') from exc
    # Today's daily high is still evolving; never call it a completed day.
    paired = (gold.keys() & exchange.keys()) - {today}
    if not paired:
        raise GoldPriceUnavailable('Tidak ada tanggal dengan pasangan kutipan emas dan kurs Yahoo.')
    winning = max(paired, key=lambda day: gold[day][0] * exchange[day][0])
    converted = (gold[winning][0] * exchange[winning][0] / TROY_OUNCE_GRAMS).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP)
    if converted <= 0:
        raise GoldPriceUnavailable('Konversi harga historis tidak sah.')
    all_days = (start + timedelta(days=i) for i in range((end - start).days + 1))
    missing = [day.isoformat() for day in all_days if day not in paired]
    return {
        'harga_maksimum_indikatif': format(converted, 'f'),
        'tanggal_maksimum': winning.isoformat(),
        'mulai': start.isoformat(), 'akhir': end.isoformat(),
        'jumlah_hari_periode': (end - start).days + 1,
        'jumlah_hari_berpasangan': len(paired),
        'jumlah_hari_tanpa_pasangan': len(missing),
        'tanggal_tanpa_pasangan': missing,
        'waktu_emas': gold[winning][1], 'waktu_kurs': exchange[winning][1],
        'simbol_emas': 'GC=F', 'simbol_kurs': 'USDIDR=X',
        'sumber': 'Yahoo Finance chart interval=1d (high GC=F × high USDIDR=X / 31.1034768)',
        'keterangan': ('Batas atas indikatif dari dua high pada tanggal bursa yang sama, bukan '
                       'harga transaksi serentak atau harga ritel Indonesia. Hari tanpa pasangan '
                       'kutipan tidak diisi; maksimum seluruh hari kalender belum terverifikasi. '
                       'Ini bukan bukti minimum harta atau haul.'),
    }
