"""Live UI only: no route interception, injected payloads or mocked responses."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent.parent / 'hasil_uji' / 'browser'
BASE = os.getenv('HIKMAH_BASE_URL', 'http://127.0.0.1:8765').rstrip('/')


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=os.getenv('HIKMAH_BROWSER_CHANNEL') or None)
        print('Chromium', b.version, BASE)
        yield b
        b.close()


@pytest.fixture
def page(browser, request):
    mobile = 'mobile' in request.node.name
    ctx = browser.new_context(base_url=BASE, locale='id-ID', viewport={
        'width': 390 if mobile else 1280, 'height': 844 if mobile else 900},
        is_mobile=mobile, has_touch=mobile)
    p = ctx.new_page()
    p.set_default_timeout(6000)
    errors, calls = [], []
    p.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.on('requestfailed', lambda r: errors.append(f'{r.url}: {r.failure}'))

    def response(r):
        if r.status >= 400:
            errors.append(f'HTTP {r.status} {r.url}')
        if r.request.method == 'POST':
            calls.append({'url': urlsplit(r.url).path, 'http': r.status})
    p.on('response', response)
    yield p
    name = request.node.name.replace('[', '-').replace(']', '')
    shots = RESULTS / 'screenshots'
    shots.mkdir(parents=True, exist_ok=True)
    try:
        p.screenshot(path=shots / (name + '.png'), timeout=10000)
        with (RESULTS / 'network.jsonl').open('a', encoding='utf-8') as f:
            print(json.dumps({'case': name, 'viewport': p.viewport_size, 'posts': calls,
                              'browser_errors': errors}, ensure_ascii=False), file=f)
    finally:
        ctx.close()
    assert not errors, errors
