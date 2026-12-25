"""API lokal: semua keputusan hukum berasal dari engine yang ada."""
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import re
from threading import Lock
from typing import Any

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

from engine.csp_solver import distribute_assets
from engine.gold_price import GoldPriceUnavailable, get_gold_price, get_historical_gold_max
from engine.jena_service import JenaService
from engine.warisan import calculate_inheritance
from engine.zakat import calculate_zakat_mal, calculate_zakat_perdagangan

app = FastAPI(title='HIKMAH API')
lock = Lock()  # Single process only; external Fuseki clients are not isolated.
frontend = Path(__file__).resolve().parent.parent / 'frontend'
app.mount('/static', StaticFiles(directory=frontend), name='static')


@app.middleware('http')
async def disable_browser_cache(request, call_next):
    res = await call_next(request)
    path = request.url.path
    if path == '/' or path.endswith('.html') or path.startswith('/static/'):
        res.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate'
        res.headers['Pragma'] = 'no-cache'
    return res


class Facts(BaseModel):
    model_config = ConfigDict(extra='allow')


class CSPRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    warisan: dict[str, Any]
    residual: dict[str, Any]


def response(data):
    def exact_json(value):
        if isinstance(value, (Decimal, Fraction)): return str(value)
        if type(value) is int and abs(value) > 9007199254740991: return str(value)
        if isinstance(value, dict): return {k: exact_json(v) for k, v in value.items()}
        if isinstance(value, list): return [exact_json(v) for v in value]
        return value
    return JSONResponse(jsonable_encoder(exact_json(data)))


def forbidden(data):
    keys = {'nisab_terpenuhi', 'haul_terpenuhi', 'status_kewajiban', 'kelas_inferensi',
            'inferensi', 'pembagian', 'pembagian_individual', 'metode_pembagian',
            'bagian_total', 'bagian_per_orang', 'nisabTerpenuhi', 'haulTerpenuhi'}
    if isinstance(data, dict): return any(k in keys or forbidden(v) for k, v in data.items())
    if isinstance(data, list): return any(forbidden(v) for v in data)
    return False


@app.get('/api/health')
def health():
    try:
        connected = JenaService().check_connection()
        return {'status': 'OK' if connected else 'CONNECTION_ERROR', 'fuseki': connected}
    except Exception:
        return {'status': 'CONNECTION_ERROR', 'fuseki': False}


@app.get('/api/harga-emas')
def harga_emas():
    try:
        return response({'status': 'SUCCESS', **get_gold_price()})
    except GoldPriceUnavailable as exc:
        return response({'status': 'PRICE_UNAVAILABLE', 'reasons': [str(exc)]})


@app.get('/api/harga-emas/historis')
def harga_emas_historis(mulai: str, akhir: str):
    try:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', mulai) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', akhir):
            raise ValueError('Tanggal harus YYYY-MM-DD')
        return response({'status': 'SUCCESS', **get_historical_gold_max(
            date.fromisoformat(mulai), date.fromisoformat(akhir))})
    except ValueError as exc:
        return response({'status': 'INVALID_INPUT', 'reasons': [str(exc)]})
    except GoldPriceUnavailable as exc:
        return response({'status': 'PRICE_UNAVAILABLE', 'reasons': [str(exc)]})


def zakat_with_market_price(data, calculation):
    payload = data.model_dump()
    if forbidden(payload):
        return response({'status': 'INVALID_INPUT', 'reasons': ['Kesimpulan inferensi bukan input.']})
    mode = payload.get('harga_otomatis', False)
    if type(mode) is not bool:
        return response({'status': 'INVALID_INPUT', 'reasons': ['harga_otomatis harus boolean.']})
    if mode:
        try:
            quote = get_gold_price()
        except GoldPriceUnavailable as exc:
            return response({'status': 'PRICE_UNAVAILABLE', 'reasons': [str(exc)]})
        if payload.get('tanggal_perhitungan') != quote['tanggal_perhitungan']:
            return response({'status': 'OUT_OF_SCOPE', 'reasons': [
                'Harga otomatis hanya untuk tanggal perhitungan hari ini (WIB).']})
        # Never trust a browser-provided price, date, or source in automatic mode.
        for key in ('harga_emas_per_gram', 'tanggal_harga_emas', 'sumber_harga_emas'):
            payload[key] = quote[key]
    with lock:
        result = calculation(payload)
    if mode:
        result['acuan_harga_emas'] = quote
    return response(result)


@app.post('/api/warisan')
def warisan(data: Facts):
    if forbidden(data.model_dump()): return response({'status': 'INVALID_INPUT', 'reasons': ['Kesimpulan inferensi bukan input.']})
    with lock: return response(calculate_inheritance(data.model_dump(), extended=True))


@app.post('/api/zakat-mal')
def mal(data: Facts):
    return zakat_with_market_price(data, calculate_zakat_mal)


@app.post('/api/zakat-perdagangan')
def perdagangan(data: Facts):
    return zakat_with_market_price(data, calculate_zakat_perdagangan)


@app.post('/api/csp/distribusi-aset')
def csp(data: CSPRequest):
    if forbidden(data.warisan) or forbidden(data.residual): return response({'status': 'INVALID_INPUT', 'reasons': ['Kesimpulan inferensi bukan input.']})
    with lock:
        result = calculate_inheritance(data.warisan, extended=True)
        if result.get('status') != 'SUCCESS': return response(result)
        return response(distribute_assets(result, data.warisan, data.residual))


@app.get('/')
def home(): return FileResponse(frontend / 'index.html')


@app.get('/favicon.ico', include_in_schema=False)
def favicon(): return FileResponse(frontend / 'favicon.svg', media_type='image/svg+xml')


@app.get('/{page}.html')
def page(page: str):
    if page not in {'warisan', 'zakat-mal', 'zakat-perdagangan'}:
        return JSONResponse({'detail': 'Not found'}, status_code=404)
    return FileResponse(frontend / f'{page}.html')
