"""Integration tests against a running Fuseki, not a Python reasoner."""
import base64
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

URL = os.getenv("FUSEKI_URL", "http://127.0.0.1:3032/hikmah").rstrip("/")
PASSWORD = os.getenv("FUSEKI_ADMIN_PASSWORD", "hikmah-local-only")
PREFIX = 'PREFIX k: <http://kbr.quran.expert/ontology#> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#> '
HEADERS = {"Authorization": "Basic " + base64.b64encode(f"admin:{PASSWORD}".encode()).decode(), "Accept": "application/sparql-results+json"}


def request(endpoint, **params):
    data = urllib.parse.urlencode(params).encode()
    headers = HEADERS if endpoint == "update" else {"Accept": "application/sparql-results+json"}
    with urllib.request.urlopen(urllib.request.Request(f"{URL}/{endpoint}", data=data, headers=headers), timeout=30) as response:
        return response.read().decode()


def update(s):
    request("update", update=PREFIX + s)


def ask(s):
    return json.loads(request("query", query=PREFIX + s))["boolean"]


def run(label, triples, expected, forbidden=(), extra=None):
    started = time.monotonic()
    token = 'test_' + uuid.uuid4().hex
    subject = 'k:' + token
    statements = [f'{subject} {t} .' for t in triples]
    failed, checks = [], []
    try:
        update('INSERT DATA { ' + ' '.join(statements) + ' }')
        for cls in expected:
            actual = ask(f'ASK {{ {subject} a k:{cls} }}')
            checks.append(f'{cls}: expected=True actual={actual}')
            if not actual:
                failed.append(f'expected {cls}, actual absent')
        for cls in forbidden:
            actual = ask(f'ASK {{ {subject} a k:{cls} }}')
            checks.append(f'{cls}: expected=False actual={actual}')
            if actual:
                failed.append(f'expected absent {cls}, actual present')
        if extra:
            failed.extend(extra(subject))
    except Exception as e:
        failed.append(f'{type(e).__name__}: {e}')
    finally:
        try:
            update(f'DELETE WHERE {{ {subject} ?p ?o }}')
            remaining = ask(f'ASK {{ {subject} ?p ?o }}')
            checks.append(f'cleanup: expected=False actual={remaining}')
            if remaining:
                failed.append('cleanup: facts or inferences remain')
        except Exception as e:
            failed.append(f'cleanup: {e}')
    print(('FAIL' if failed else 'PASS') + f' {label} ({time.monotonic() - started:.2f}s): ' + '; '.join(checks + failed), flush=True)
    return not failed


def waris(**values):
    triples = ['a k:KasusWarisDalamCakupan']
    for key, value in values.items():
        literal = str(value).lower() if isinstance(value, bool) else f'"{value}"^^xsd:nonNegativeInteger'
        triples.append(f'k:{key} {literal}')
    return triples


def aset(kind, purpose=None):
    return [f'a k:{kind}'] + ([f'k:tujuanKepemilikan "{purpose}"^^xsd:string'] if purpose else [])


def change(subject):
    try:
        update(f'DELETE DATA {{ {subject} k:tujuanKepemilikan "pribadi"^^xsd:string }}; INSERT DATA {{ {subject} k:tujuanKepemilikan "dijual_kembali"^^xsd:string }}')
        old = ask(f'ASK {{ {subject} a k:BarangPribadiNonZakat }}')
        new = ask(f'ASK {{ {subject} a k:StokDagang }}')
        failures = [] if new and not old else [f'after update expected old=False new=True, actual old={old} new={new}']
        update(f'DELETE DATA {{ {subject} k:tujuanKepemilikan "dijual_kembali"^^xsd:string }}')
        after_delete = ask(f'ASK {{ {subject} a k:StokDagang }}')
        if after_delete:
            failures.append(f'after deletion expected StokDagang=False, actual={after_delete}')
        print(f'  refresh: expected old=False new=True after_delete=False; actual old={old} new={new} after_delete={after_delete}', flush=True)
        return failures
    finally:
        update(f'DELETE DATA {{ {subject} k:tujuanKepemilikan "dijual_kembali"^^xsd:string }}')


def metadata(subject):
    ok = ask(f'ASK {{ {subject} a ?c . ?c k:kodeAturan "WR07"; k:didukungOleh ?d . ?d k:kodeAyat ?ayat; k:teksArab ?arab; k:terjemahanIndo ?terjemahan }}')
    return [] if ok else ['expected WR07 code and verse metadata; actual absent']


def main():
    tests = [
        ('T01',waris(jumlahIstri=1,jumlahAnak=1),['BagianIstriSeperdelapan'],[]),
        ('T02',waris(jumlahIstri=1,jumlahAnak=0),['BagianIstriSeperempat'],[]),
        ('T03',waris(jumlahSuami=1,jumlahAnak=1),['BagianSuamiSeperempat'],[]),
        ('T04',waris(jumlahSuami=1,jumlahAnak=0),['BagianSuamiSetengah'],[]),
        ('T05',waris(ibuHidup=True,jumlahAnak=1),['BagianIbuSeperenam'],[]),
        ('T06',waris(ayahHidup=True,jumlahAnak=1),['BagianDasarAyahSeperenam'],[]),
        ('T07',waris(jumlahAnakLakiLaki=1),['AnakLakiLakiAshabah'],[]),
        ('T08',waris(jumlahAnakLakiLaki=1,jumlahSaudaraKandung=1),['AnakLakiLakiAshabah','SaudaraKandungTerhalangOlehAnakLakiLaki'],[]),
        ('T09',waris(jumlahAnakLakiLaki=0,jumlahAnakPerempuan=1),['BagianAnakPerempuanTunggal'],[]),
        ('T10',waris(jumlahAnakLakiLaki=0,jumlahAnakPerempuan=2),['BagianAnakPerempuanDuaPertiga'],[]),
    ]
    for i, (kind, purpose, cls) in enumerate([('Uang','simpanan','AsetSimpananZakat'),('Emas','simpanan','EmasSimpananZakat'),('Barang','dijual_kembali','StokDagang'),('Uang','kas_usaha','KasDagang'),('Piutang','piutang_lancar','PiutangDagangLancar'),('Barang','pribadi','BarangPribadiNonZakat'),('Barang','operasional','BarangOperasionalNonZakat')],11):
        tests.append((f'T{i}',aset(kind,purpose),[cls],[]))
    for label, kind, vals, positive in [('T18','KasusZakatPribadi',(True,True,True),True),('T19','KasusZakatPerdagangan',(True,True,True),True),('T20','KasusZakatPribadi',(True,False,True),False),('T21','KasusZakatPribadi',(True,True,False),False),('T22','KasusZakatPribadi',(None,True,True),False)]:
        facts = [f'a k:{kind}'] + [f'k:{p} {str(v).lower()}' for p,v in zip(('kepemilikanPenuh','nisabTerpenuhi','haulTerpenuhi'),vals) if v is not None]
        tests.append((label,facts,['KasusZakat','ZakatWajibDalamCakupan'] if positive else [],[] if positive else ['ZakatWajibDalamCakupan']))
    tests += [
        ('unknown child',waris(jumlahIstri=1),[],['BagianIstriSeperempat','BagianIstriSeperdelapan']),
        ('zero wife',waris(jumlahIstri=0,jumlahAnak=1),[],['BagianIstriSeperempat','BagianIstriSeperdelapan']),
        ('outside scope',['a k:KasusWarisan','k:jumlahAnakLakiLaki "1"^^xsd:nonNegativeInteger'],[],['AnakLakiLakiAshabah']),
        ('unknown purpose',aset('Barang'),[],['StokDagang','BarangPribadiNonZakat','BarangOperasionalNonZakat']),
        ('boolean false',waris(ibuHidup=False,jumlahAnak=1),[],['BagianIbuSeperenam']),
        ('multiple',waris(jumlahIstri=1,jumlahAnak=1,ibuHidup=True,ayahHidup=True,jumlahAnakLakiLaki=1),['BagianIstriSeperdelapan','BagianIbuSeperenam','BagianDasarAyahSeperenam','AnakLakiLakiAshabah'],[]),
    ]
    results = [run(*case) for case in tests]
    results.append(run('update and retract',aset('Barang','pribadi'),['BarangPribadiNonZakat'],extra=change))
    results.append(run('metadata',waris(jumlahAnakLakiLaki=1),['AnakLakiLakiAshabah'],extra=metadata))
    # A sibling count on a different URI must not combine with WR07.
    other = 'k:test_' + uuid.uuid4().hex
    try:
        update(f'INSERT DATA {{ {other} k:jumlahSaudaraKandung "1"^^xsd:nonNegativeInteger }}')
        results.append(run('separate URIs',waris(jumlahAnakLakiLaki=1),['AnakLakiLakiAshabah'],['SaudaraKandungTerhalangOlehAnakLakiLaki']))
    finally:
        update(f'DELETE WHERE {{ {other} ?p ?o }}')
    print(f'{sum(results)}/{len(results)} PASS')
    return 0 if all(results) else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(f'FAIL setup: {exc}', file=sys.stderr)
        sys.exit(1)
