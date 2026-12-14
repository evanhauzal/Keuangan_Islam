"""Prototipe zakat: klasifikasi dan kewajiban hanya berasal dari Jena."""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from functools import wraps
import uuid

from hijridate import Gregorian, Hijri
from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD

from engine.jena_service import JenaService, JenaError, JenaConnectionError, KBR

K = Namespace(KBR)
CLASSES = {
    'AsetSimpananZakat': ('AS01', 'uang'), 'EmasSimpananZakat': ('AS02', 'emas'),
    'StokDagang': ('AS03', 'perdagangan'), 'KasDagang': ('AS04', 'perdagangan'),
    'PiutangDagangLancar': ('AS05', 'perdagangan'),
    'BarangPribadiNonZakat': ('AS06', 'pribadi'), 'BarangOperasionalNonZakat': ('AS07', 'operasional'),
}


class ZakatError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message
        super().__init__(message)


def exact_decimal_context(function):
    @wraps(function)
    def call(*args, **kwargs):
        with localcontext() as context:
            context.prec = 128
            return function(*args, **kwargs)
    return call


def need(obj, key):
    if not isinstance(obj, dict):
        raise ZakatError('INVALID_INPUT', 'Input harus berupa objek.')
    if key not in obj or obj[key] is None:
        raise ZakatError('INCOMPLETE_DATA', f'{key} belum diketahui.')
    return obj[key]


def number(value, field, positive=False):
    if isinstance(value, (bool, float)) or not isinstance(value, (str, int, Decimal)):
        raise ZakatError('INVALID_INPUT', f'{field} harus integer atau desimal eksak, bukan float.')
    try:
        n = Decimal(value)
    except (InvalidOperation, ValueError):
        raise ZakatError('INVALID_INPUT', f'{field} tidak valid.')
    if not n.is_finite() or n < 0 or (positive and n <= 0):
        raise ZakatError('INVALID_INPUT', f'{field} harus {"positif" if positive else "nonnegatif"}.')
    if n.adjusted() > 30 or not -12 <= n.as_tuple().exponent <= 30:
        raise ZakatError('OUT_OF_SCOPE', f'{field} melebihi batas presisi numerik prototipe.')
    return n


def day(value, field):
    if not isinstance(value, str):
        raise ZakatError('INVALID_INPUT', f'{field} harus tanggal ISO YYYY-MM-DD.')
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError()
        return parsed
    except ValueError:
        raise ZakatError('INVALID_INPUT', f'{field} tidak valid.')


def required_bool(obj, key):
    value = need(obj, key)
    if type(value) is not bool:
        raise ZakatError('INVALID_INPUT', f'{key} harus boolean.')
    return value


def exact(n):
    return int(n) if n == n.to_integral_value() else format(n.normalize(), 'f')


def validate_zakat_input(data):
    kind = need(data, 'jenis_konsultasi')
    if kind not in ('zakat_mal', 'zakat_perdagangan'):
        raise ZakatError('INVALID_INPUT', 'jenis_konsultasi tidak didukung.')
    today = day(need(data, 'tanggal_perhitungan'), 'tanggal_perhitungan')
    number(need(data, 'harga_emas_per_gram'), 'harga_emas_per_gram', True)
    price_date = day(need(data, 'tanggal_harga_emas'), 'tanggal_harga_emas')
    if price_date != today:
        raise ZakatError('OUT_OF_SCOPE', 'Harga emas harus bertanggal sama dengan tanggal perhitungan.')
    source = need(data, 'sumber_harga_emas')
    if not isinstance(source, str) or not source.strip():
        raise ZakatError('INVALID_INPUT', 'Sumber harga emas harus diisi.')
    assets = need(data, 'aset')
    if not isinstance(assets, list) or not assets:
        raise ZakatError('INCOMPLETE_DATA', 'Daftar aset harus diketahui dan tidak kosong.')
    ids, names = set(), set()
    for asset in assets:
        aid, name = need(asset, 'id'), need(asset, 'nama')
        if not isinstance(aid, str) or not aid.strip() or aid in ids or not isinstance(name, str) or not name.strip() or name.strip().casefold() in names:
            raise ZakatError('INVALID_INPUT', 'ID aset harus unik dan nama tidak boleh kosong.')
        ids.add(aid); names.add(name.strip().casefold())
        if need(asset, 'jenis') not in ('uang', 'emas', 'barang', 'piutang'):
            raise ZakatError('OUT_OF_SCOPE', 'Jenis aset tidak didukung.')
        purpose = need(asset, 'tujuan')
        if not isinstance(purpose, str) or not purpose.strip():
            raise ZakatError('INVALID_INPUT', 'Tujuan kepemilikan tidak valid.')
        if not required_bool(asset, 'kepemilikan_penuh'):
            raise ZakatError('OUT_OF_SCOPE', 'Aset tanpa kepemilikan penuh memerlukan penilaian lanjutan.')
        if asset['jenis'] == 'emas':
            grams = number(need(asset, 'berat_emas_gram'), 'berat_emas_gram')
            purity = number(need(asset, 'kadar_emas'), 'kadar_emas', True)
            if purity > 1: raise ZakatError('INVALID_INPUT', 'kadar_emas harus > 0 dan <= 1.')
            if 'nilai_rupiah' in asset:
                raise ZakatError('INVALID_INPUT', 'Nilai emas dihitung dari berat dan harga; jangan masukkan nilai dua kali.')
        else:
            number(need(asset, 'nilai_rupiah'), 'nilai_rupiah')
        if kind == 'zakat_mal' and purpose == 'simpanan':
            start = day(need(asset, 'tanggal_mulai_milik'), 'tanggal_mulai_milik')
            if start > today: raise ZakatError('INVALID_INPUT', 'Tanggal mulai kepemilikan setelah tanggal perhitungan.')
        if 'tanggal_mulai_milik' in asset and asset['tanggal_mulai_milik'] is not None:
            if day(asset['tanggal_mulai_milik'], 'tanggal_mulai_milik') > today:
                raise ZakatError('INVALID_INPUT', 'Tanggal mulai kepemilikan setelah perhitungan.')
    if kind == 'zakat_perdagangan':
        if not isinstance(need(data, 'nama_usaha'), str) or not data['nama_usaha'].strip():
            raise ZakatError('INVALID_INPUT', 'Nama usaha tidak valid.')
        start = day(need(data, 'tanggal_mulai_usaha'), 'tanggal_mulai_usaha')
        if start > today: raise ZakatError('INVALID_INPUT', 'Tanggal mulai usaha setelah perhitungan.')
        debts = need(data, 'utang')
        if not isinstance(debts, list): raise ZakatError('INVALID_INPUT', 'Utang harus berupa daftar.')
        ids, names = set(), set()
        for debt in debts:
            did = need(debt, 'id'); name = need(debt, 'nama')
            if not isinstance(did, str) or not did.strip() or did in ids or not isinstance(name, str) or not name.strip() or name.strip().casefold() in names:
                raise ZakatError('INVALID_INPUT', 'ID utang harus unik dan nama tidak boleh kosong.')
            ids.add(did); names.add(name.strip().casefold()); total = number(need(debt, 'nominal'), 'nominal utang')
            installments = need(debt, 'angsuran')
            if not isinstance(installments, list): raise ZakatError('INVALID_INPUT', 'angsuran harus daftar; gunakan [] untuk utang sekaligus.')
            if installments:
                if not required_bool(debt, 'jadwal_lengkap'):
                    raise ZakatError('INCOMPLETE_DATA', 'Jadwal angsuran harus lengkap.')
                subtotal = Decimal(0)
                for item in installments:
                    subtotal += number(need(item, 'nominal'), 'nominal angsuran')
                    day(need(item, 'tanggal_jatuh_tempo'), 'tanggal_jatuh_tempo')
                if subtotal != total: raise ZakatError('INCOMPLETE_DATA', 'Total jadwal angsuran harus sama dengan saldo utang.')
            else:
                day(need(debt, 'tanggal_jatuh_tempo'), 'tanggal_jatuh_tempo')
    return True


@exact_decimal_context
def calculate_nisab(gold_price):
    return Decimal(85) * number(gold_price, 'harga_emas_per_gram', True)


def hijri_anniversary(start):
    try:
        h = Gregorian(start.year, start.month, start.day).to_hijri()
        try:
            end = Hijri(h.year + 1, h.month, h.day).to_gregorian()
        except ValueError:
            # 30th in a 29-day corresponding month: use the final day.
            if h.day != 30: raise
            end = Hijri(h.year + 1, h.month, 29).to_gregorian()
        return date(end.year, end.month, end.day)
    except (ValueError, OverflowError) as exc:
        raise ZakatError('OUT_OF_SCOPE', f'Tanggal di luar rentang kalender Umm al-Qura: {exc}')


@exact_decimal_context
def calculate_haul(history, calculation_date, basis, gold_price):
    """Minimum harian terverifikasi: bukan sekadar dua snapshot."""
    if not isinstance(history, dict):
        raise ZakatError('INCOMPLETE_DATA', 'Riwayat harian terverifikasi diperlukan.')
    if need(history, 'jenis_bukti') != 'minimum_harian_terverifikasi':
        raise ZakatError('INCOMPLETE_DATA', 'Diperlukan minimum harta dan maksimum harga emas yang terverifikasi untuk setiap hari.')
    records = need(history, 'catatan')
    if not isinstance(records, list) or not records:
        raise ZakatError('INCOMPLETE_DATA', 'Catatan riwayat harian kosong.')
    ordered = []
    for item in records:
        dt = day(need(item, 'tanggal'), 'tanggal riwayat')
        low = number(need(item, 'minimum_basis'), 'minimum_basis')
        high = number(need(item, 'maksimum_harga_emas'), 'maksimum_harga_emas', True)
        ordered.append((dt, low, high))
    if any(ordered[i][0] + timedelta(days=1) != ordered[i+1][0] for i in range(len(ordered)-1)):
        raise ZakatError('INCOMPLETE_DATA', 'Riwayat harus berurutan dan mencakup setiap hari tanpa celah.')
    if ordered[-1][0] != calculation_date:
        raise ZakatError('INCOMPLETE_DATA', 'Riwayat harus berakhir pada tanggal perhitungan.')
    if ordered[-1][1] > basis or ordered[-1][2] < gold_price:
        raise ZakatError('INVALID_INPUT', 'Minimum basis/maksimum harga hari terakhir tidak konsisten dengan nilai saat ini.')
    if hijri_anniversary(ordered[0][0]) > calculation_date:
        raise ZakatError('INCOMPLETE_DATA', 'Riwayat tidak mencakup satu tahun Hijriah penuh.')
    streak = None
    for dt, low, high in ordered:
        threshold = Decimal(85) if history.get('unit') == 'gram_emas_murni' else calculate_nisab(high)
        if low < threshold:
            streak = None
        elif streak is None:
            streak = dt
    met = streak is not None and hijri_anniversary(streak) <= calculation_date
    return {'terpenuhi': met, 'mulai_nisab_berkelanjutan': streak.isoformat() if streak else None,
            'anniversary': hijri_anniversary(streak).isoformat() if streak else None,
            'jumlah_hari_tercatat': len(ordered), 'metode': 'Umm al-Qura; minimum basis dan maksimum harga terverifikasi setiap hari'}


def validate_mal_history_ownership(data, classified, history):
    """A combined daily minimum cannot prove the contribution of a later asset.

    Deposits into an *existing* savings asset are already represented by its
    daily minimum; they do not restart haul. Separate assets first owned after
    the combined history starts require attributable evidence, not an assumed
    ownership date or an automatic reset of the older asset's haul.
    """
    first_day = day(history['catatan'][0]['tanggal'], 'tanggal riwayat')
    for asset, decision in zip(data['aset'], classified):
        if decision['kelompok'] not in ('uang', 'emas'):
            continue
        owned_since = day(asset['tanggal_mulai_milik'], 'tanggal_mulai_milik')
        if owned_since > first_day:
            raise ZakatError('INCOMPLETE_DATA',
                             f'Aset {asset["id"]} baru dimiliki {owned_since.isoformat()}, setelah awal '
                             f'riwayat gabungan {first_day.isoformat()}. Riwayat minimum gabungan tidak '
                             'membuktikan kontribusi aset tersebut sebelum dimiliki. Aplikasi belum '
                             'menerima rincian harian per aset; minta pemeriksaan ahli, jangan '
                             'mengulang haul simpanan lama secara otomatis.')


@exact_decimal_context
def deductible_debts(data):
    today = day(data['tanggal_perhitungan'], 'tanggal_perhitungan')
    try: limit = today.replace(year=today.year + 1)
    except ValueError: limit = today.replace(year=today.year + 1, day=28)
    details = []
    for debt in data['utang']:
        items = debt['angsuran'] or [{'nominal': debt['nominal'], 'tanggal_jatuh_tempo': debt['tanggal_jatuh_tempo']}]
        relevant = sum((number(x['nominal'], 'angsuran') for x in items if day(x['tanggal_jatuh_tempo'], 'tanggal') <= limit), Decimal(0))
        total = number(debt['nominal'], 'nominal utang')
        details.append({'id': debt['id'], 'nama': debt['nama'], 'saldo': exact(total),
                        'pengurang': exact(relevant), 'tidak_dikurangkan': exact(total - relevant),
                        'batas_periode': limit.isoformat(),
                        'rincian': [{'tanggal_jatuh_tempo': x['tanggal_jatuh_tempo'],
                                     'nominal': exact(number(x['nominal'], 'angsuran')),
                                     'diperhitungkan': day(x['tanggal_jatuh_tempo'], 'tanggal') <= limit} for x in items]})
    return details


def build_zakat_rdf(data, case_uri):
    JenaService._validate_case(case_uri)
    validate_zakat_input(data)
    g = Graph(); case = URIRef(case_uri)
    g.add((case, RDF.type, K.KasusZakatPribadi if data['jenis_konsultasi'] == 'zakat_mal' else K.KasusZakatPerdagangan))
    # OWL 2's datatype map does not include xsd:date. Calendar semantics are
    # preserved by strict ISO validation above and Python datetime.date; RDF
    # stores the validated day-only lexical form as xsd:string.
    g.add((case, K.tanggalPerhitungan, Literal(data['tanggal_perhitungan'], datatype=XSD.string)))
    g.add((case, K.hargaEmasPerGram, Literal(format(number(data['harga_emas_per_gram'], 'harga'), 'f'), datatype=XSD.decimal)))
    types = {'uang': K.Uang, 'emas': K.Emas, 'barang': K.Barang, 'piutang': K.Piutang}
    for i, asset in enumerate(data['aset']):
        node = URIRef(f'{case_uri}:aset:{i}')
        g.add((case, K.memilikiAset, node)); g.add((node, RDF.type, types[asset['jenis']]))
        g.add((node, K.namaAset, Literal(asset['nama'], datatype=XSD.string)))
        g.add((node, K.tujuanKepemilikan, Literal(asset['tujuan'], datatype=XSD.string)))
        if asset['jenis'] == 'emas':
            g.add((node, K.beratEmasGram, Literal(format(number(asset['berat_emas_gram'], 'berat'), 'f'), datatype=XSD.decimal)))
        else:
            g.add((node, K.nilaiRupiah, Literal(format(number(asset['nilai_rupiah'], 'nilai'), 'f'), datatype=XSD.decimal)))
        if asset.get('tanggal_mulai_milik'):
            g.add((node, K.tanggalMulaiMilik, Literal(asset['tanggal_mulai_milik'], datatype=XSD.string)))
    for i, debt in enumerate(data.get('utang', [])):
        node = URIRef(f'{case_uri}:utang:{i}')
        g.add((case, K.memilikiUtang, node)); g.add((node, RDF.type, K.Utang))
        g.add((node, K.nominalUtang, Literal(format(number(debt['nominal'], 'nominal'), 'f'), datatype=XSD.decimal)))
    return g


def classify_assets(data, case_uri, service):
    case = URIRef(case_uri).n3()
    query = f'''PREFIX k: <{KBR}>
    SELECT DISTINCT ?asset ?class ?code ?ketentuan ?kodeAyat ?teksArab ?terjemahan WHERE {{
      {case} k:memilikiAset ?asset . ?asset a ?class .
      ?class k:kodeAturan ?code; k:ketentuan ?ketentuan; k:didukungOleh ?ayat .
      ?ayat k:kodeAyat ?kodeAyat; k:teksArab ?teksArab; k:terjemahanIndo ?terjemahan .
    }} ORDER BY ?asset ?code ?kodeAyat'''
    rows = [{k: v['value'] for k, v in r.items()} for r in service.execute_query(query)['results']['bindings']]
    result = []
    for i, asset in enumerate(data['aset']):
        uri = f'{case_uri}:aset:{i}'
        found = [r for r in rows if r['asset'] == uri and r['class'].startswith(KBR) and r['class'][len(KBR):] in CLASSES]
        classes = {r['class'][len(KBR):] for r in found}
        if not classes: raise ZakatError('OUT_OF_SCOPE', f'Aset {asset["id"]} belum memiliki klasifikasi yang didukung.')
        if len(classes) != 1: raise ZakatError('INFERENCE_CONFLICT', f'Aset {asset["id"]} memiliki klasifikasi bertentangan.')
        cls = next(iter(classes)); code, group = CLASSES[cls]
        if not all(r.get('code') == code and r.get('kodeAyat') and r.get('teksArab') and r.get('terjemahan') for r in found):
            raise ZakatError('INSUFFICIENT_KNOWLEDGE', f'Metadata aturan {code} tidak lengkap.')
        result.append({'id': asset['id'], 'nama': asset['nama'], 'uri': uri, 'kelas': cls, 'aturan': code,
                       'kelompok': group, 'ketentuan': found[0]['ketentuan'],
                       'dalil': [{'kode': r['kodeAyat'], 'arab': r['teksArab'], 'terjemahan': r['terjemahan']} for r in found]})
    return result


def verify_snapshot(service, graph):
    """Bandingkan nilai input pada properti literal tanpa membaca inference sebagai input."""
    pairs = {(s, p) for s, p, o in graph if isinstance(o, Literal)}
    if not pairs:
        return
    values = ' '.join(f'({s.n3()} {p.n3()})' for s, p in sorted(pairs, key=lambda x: (str(x[0]), str(x[1]))))
    query = f'SELECT ?s ?p ?o WHERE {{ VALUES (?s ?p) {{ {values} }} ?s ?p ?o }}'
    rows = service.execute_query(query)['results']['bindings']
    actual = {(r['s']['value'], r['p']['value'], r['o']['value'], r['o'].get('datatype') or str(XSD.string)) for r in rows}
    expected = {(str(s), str(p), str(o), str(o.datatype or XSD.string)) for s,p,o in graph if (s,p) in pairs and isinstance(o,Literal)}
    if actual != expected:
        raise ZakatError('INFERENCE_CONFLICT', 'Fakta aset atau kasus berubah selama reasoning.')
    cases = {s for s, p, o in graph if p == RDF.type and o in (K.KasusZakatPribadi, K.KasusZakatPerdagangan)}
    if len(cases) != 1:
        raise ZakatError('INFERENCE_CONFLICT', 'Snapshot kasus tidak valid.')
    case = next(iter(cases))
    query = f'SELECT ?p ?o WHERE {{ VALUES ?p {{ {K.memilikiAset.n3()} {K.memilikiUtang.n3()} }} {case.n3()} ?p ?o }}'
    rows = service.execute_query(query)['results']['bindings']
    actual_links = {(r['p']['value'], r['o']['value']) for r in rows}
    expected_links = {(str(p), str(o)) for s,p,o in graph if s == case and p in (K.memilikiAset, K.memilikiUtang)}
    if actual_links != expected_links:
        raise ZakatError('INFERENCE_CONFLICT', 'Daftar aset atau utang berubah selama reasoning.')


@exact_decimal_context
def calculate_zakat(data, jena_service=None):
    service = jena_service or JenaService(); case = 'urn:hikmah:case:' + uuid.uuid4().hex
    inserted = False; result = None
    try:
        validate_zakat_input(data)
        if not service.check_connection(): raise JenaConnectionError('Fuseki tidak dapat diakses.')
        graph = build_zakat_rdf(data, case); inserted = True; service.insert_facts(graph)
        classified = classify_assets(data, case, service)
        initial_case = service.get_inferences(case)
        expected_type = 'KasusZakatPribadi' if data['jenis_konsultasi'] == 'zakat_mal' else 'KasusZakatPerdagangan'
        types = {r.get('class') for r in initial_case}
        if KBR+expected_type not in types or KBR+'KasusZakat' not in types:
            raise ZakatError('INSUFFICIENT_KNOWLEDGE', 'Tipe kasus zakat atau superclass tidak tersedia.')
        if KBR+'ZakatWajibDalamCakupan' in types:
            raise ZakatError('INFERENCE_CONFLICT', 'Kewajiban sudah muncul sebelum fakta evaluasi dikirim.')
        groups = {x['kelompok'] for x in classified if x['kelompok'] not in ('pribadi', 'operasional')}
        kind = data['jenis_konsultasi']
        if kind == 'zakat_mal':
            if 'perdagangan' in groups or any(x['kelompok'] == 'operasional' for x in classified):
                raise ZakatError('OUT_OF_SCOPE', 'Aset usaha tidak termasuk kelompok zakat pribadi.')
            if len(groups) > 1: raise ZakatError('OUT_OF_SCOPE', 'Penggabungan nisab uang dan emas belum ditetapkan.')
        elif groups - {'perdagangan'} or any(x['kelompok'] == 'pribadi' for x in classified):
            raise ZakatError('OUT_OF_SCOPE', 'Aset pribadi tidak termasuk kelompok perdagangan.')
        if not groups:
            raise ZakatError('INSUFFICIENT_KNOWLEDGE', 'Tidak ada kandidat basis zakat dalam cakupan.')
        group = next(iter(groups)); price = number(data['harga_emas_per_gram'], 'harga', True)
        total = Decimal(0); excluded = Decimal(0); gold = Decimal(0)
        for asset, classification in zip(data['aset'], classified):
            value = number(asset['berat_emas_gram'], 'berat') * number(asset['kadar_emas'], 'kadar') * price if asset['jenis'] == 'emas' else number(asset['nilai_rupiah'], 'nilai')
            classification['nilai_rupiah'] = exact(value)
            if classification['kelompok'] == group:
                total += value
                if group == 'emas': gold += number(asset['berat_emas_gram'], 'berat') * number(asset['kadar_emas'], 'kadar')
            else: excluded += value
        debt_details = deductible_debts(data) if kind == 'zakat_perdagangan' else []
        deduction = sum((Decimal(str(d['pengurang'])) for d in debt_details), Decimal(0))
        basis = max(Decimal(0), total-deduction); nisab = calculate_nisab(price)
        basis_for_history = gold if group == 'emas' else basis
        history = need(data, 'riwayat')
        expected_unit = 'gram_emas_murni' if group == 'emas' else 'rupiah'
        if need(history, 'unit') != expected_unit: raise ZakatError('INVALID_INPUT', f'Unit riwayat harus {expected_unit}.')
        records = need(history, 'catatan')
        if kind == 'zakat_perdagangan' and isinstance(records, list) and records:
            if day(data['tanggal_mulai_usaha'], 'tanggal_mulai_usaha') > day(need(records[0], 'tanggal'), 'tanggal riwayat'):
                raise ZakatError('INCOMPLETE_DATA', 'Riwayat usaha tidak boleh mendahului tanggal usaha.')
        haul = calculate_haul(history, day(data['tanggal_perhitungan'], 'tanggal_perhitungan'), basis_for_history, price)
        if kind == 'zakat_mal':
            validate_mal_history_ownership(data, classified, history)
        met = gold >= 85 if group == 'emas' else basis >= nisab
        verify_snapshot(service, graph)
        second = Graph(); uri=URIRef(case)
        for p, value in [(K.kepemilikanPenuh, True), (K.nisabTerpenuhi, met), (K.haulTerpenuhi, haul['terpenuhi'])]:
            second.add((uri, p, Literal(value, datatype=XSD.boolean)))
        second.add((uri, K.nilaiBasisZakat, Literal(format(basis, 'f'), datatype=XSD.decimal)))
        second.add((uri, K.kategoriBasisZakat, Literal(group, datatype=XSD.string)))
        service.insert_facts(second)
        inferred = service.get_inferences(case)
        verify_snapshot(service, graph + second)
        original = [{k:v for k,v in item.items() if k != 'nilai_rupiah'} for item in classified]
        if classify_assets(data, case, service) != original:
            raise ZakatError('INFERENCE_CONFLICT', 'Klasifikasi aset berubah antara tahap reasoning.')
        final_types = {r.get('class') for r in inferred}
        if KBR+expected_type not in final_types or KBR+'KasusZakat' not in final_types:
            raise ZakatError('INFERENCE_CONFLICT', 'Tipe kasus berubah antara tahap reasoning.')
        obligation = [r for r in inferred if r.get('class') == KBR+'ZakatWajibDalamCakupan']
        if obligation and not (met and haul['terpenuhi']):
            raise ZakatError('INFERENCE_CONFLICT', 'ZK01 bertentangan dengan fakta nisab/haul.')
        if not obligation and met and haul['terpenuhi']:
            raise ZakatError('INSUFFICIENT_KNOWLEDGE', 'ZK01 tidak ditemukan walaupun premis terpenuhi.')
        if obligation and not any(r.get('code') == 'ZK01' and r.get('kodeAyat') and r.get('teksArab') and r.get('terjemahan') for r in obligation):
            raise ZakatError('INSUFFICIENT_KNOWLEDGE', 'Metadata ZK01 tidak lengkap.')
        # A false derived condition is factual, not an OWL-inferred negative legal class.
        due = bool(obligation)
        amount = (basis * Decimal('0.025')).quantize(Decimal('1'), rounding=ROUND_HALF_UP) if due else None
        result = {'status': 'SUCCESS', 'jenis_zakat': kind, 'case_uri': case, 'kelompok_basis': group,
                  'aset': classified, 'total_aset_terhitung': exact(total), 'total_aset_dikecualikan': exact(excluded),
                  'utang': debt_details, 'total_pengurang': exact(deduction), 'basis_zakat': exact(basis),
                  'harga_emas_per_gram': exact(price), 'sumber_harga_emas': data['sumber_harga_emas'],
                  'tanggal_harga_emas': data['tanggal_harga_emas'], 'nisab_rupiah': exact(nisab),
                  'nisab_terpenuhi': met, 'haul_terpenuhi': haul['terpenuhi'], 'bukti_haul': haul,
                  'status_syarat_teruji': 'TERPENUHI' if met and haul['terpenuhi'] else 'BELUM_TERPENUHI',
                  'status_kewajiban': 'WAJIB_DALAM_CAKUPAN' if due else 'BELUM_DAPAT_DITENTUKAN',
                  'nominal_zakat': int(amount) if amount is not None else None,
                  'zakat_emas_gram': exact(gold * Decimal('0.025')) if due and group == 'emas' else None,
                  'tarif_zakat': '2.5%', 'inferensi_kewajiban': obligation,
                  'aturan_aktif': sorted({x['aturan'] for x in classified} | ({'ZK01'} if due else set())),
                  'trace': ['Validasi input dan aset.', 'Klasifikasi aset melalui Jena.', 'Basis, nisab dan haul dihitung dari fakta.', 'Kewajiban diperiksa melalui ZK01.'],
                  'keterbatasan': ['Indikasi akademik, bukan fatwa; perlukan validasi pakar.', 'ZK01 tidak menyatakan status hukum negatif.']}
    except ZakatError as e: result = {'status': e.status, 'status_kewajiban': 'BELUM_DAPAT_DITENTUKAN', 'reasons': [e.message]}
    except JenaConnectionError as e: result = {'status': 'CONNECTION_ERROR', 'status_kewajiban': 'BELUM_DAPAT_DITENTUKAN', 'reasons': [str(e)]}
    except JenaError as e: result = {'status': 'REASONING_ERROR', 'status_kewajiban': 'BELUM_DAPAT_DITENTUKAN', 'reasons': [str(e)]}
    except Exception as e: result = {'status': 'REASONING_ERROR', 'status_kewajiban': 'BELUM_DAPAT_DITENTUKAN', 'reasons': [str(e)]}
    finally:
        if inserted:
            try: service.delete_case(case)
            except Exception as e: result = {'status': 'REASONING_ERROR', 'status_kewajiban': 'BELUM_DAPAT_DITENTUKAN', 'reasons': [f'Pembersihan gagal {case}: {e}']}
    return result


def calculate_zakat_mal(data, jena_service=None):
    if not isinstance(data, dict): return {'status': 'INVALID_INPUT', 'reasons': ['Input harus berupa objek.']}
    if data.get('jenis_konsultasi') is None: return {'status': 'INCOMPLETE_DATA', 'reasons': ['Jenis konsultasi belum diketahui.']}
    if data.get('jenis_konsultasi') != 'zakat_mal': return {'status': 'INVALID_INPUT', 'reasons': ['Jenis konsultasi bukan zakat_mal.']}
    return calculate_zakat(data, jena_service)


def calculate_zakat_perdagangan(data, jena_service=None):
    if not isinstance(data, dict): return {'status': 'INVALID_INPUT', 'reasons': ['Input harus berupa objek.']}
    if data.get('jenis_konsultasi') is None: return {'status': 'INCOMPLETE_DATA', 'reasons': ['Jenis konsultasi belum diketahui.']}
    if data.get('jenis_konsultasi') != 'zakat_perdagangan': return {'status': 'INVALID_INPUT', 'reasons': ['Jenis konsultasi bukan zakat_perdagangan.']}
    return calculate_zakat(data, jena_service)
