"""Perhitungan waris terbatas; kesimpulan hukum berasal dari Fuseki."""
from fractions import Fraction
import uuid

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD
from engine.jena_service import JenaError, JenaConnectionError, JenaService, KBR

K = Namespace(KBR)
FIXED = {
    'BagianIstriSeperdelapan': ('Istri', Fraction(1, 8), 'WR01'),
    'BagianIstriSeperempat': ('Istri', Fraction(1, 4), 'WR02'),
    'BagianSuamiSeperempat': ('Suami', Fraction(1, 4), 'WR03'),
    'BagianSuamiSetengah': ('Suami', Fraction(1, 2), 'WR04'),
    'BagianIbuSeperenam': ('Ibu', Fraction(1, 6), 'WR05'),
    'BagianDasarAyahSeperenam': ('Ayah', Fraction(1, 6), 'WR06'),
    'BagianAnakPerempuanTunggal': ('Anak perempuan', Fraction(1, 2), 'WR09'),
    'BagianAnakPerempuanDuaPertiga': ('Anak perempuan', Fraction(2, 3), 'WR10'),
}
COUNTS = ('jumlah_istri', 'jumlah_suami', 'jumlah_anak_laki_laki', 'jumlah_anak_perempuan',
          'jumlah_saudara_kandung', 'jumlah_saudara_seayah', 'jumlah_saudara_seibu')
BOOLEANS = ('ayah_hidup', 'ibu_hidup')


class WarisanError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message
        super().__init__(message)


def required(obj, key):
    if not isinstance(obj, dict):
        raise WarisanError('INVALID_INPUT', 'Input harus berupa object/dictionary.')
    if key not in obj or obj[key] is None:
        raise WarisanError('INCOMPLETE_DATA', f'{key} belum diketahui.')
    return obj[key]


def integer(value, name):
    if type(value) is not int or value < 0:
        raise WarisanError('INVALID_INPUT', f'{name} harus integer nonnegatif, bukan boolean atau float.')
    return value


def boolean(value, name):
    if type(value) is not bool:
        raise WarisanError('INVALID_INPUT', f'{name} harus boolean.')
    return value


def validate_input(data):
    gender = required(data, 'jenis_kelamin_pewaris')
    if gender not in ('laki_laki', 'perempuan'):
        raise WarisanError('INVALID_INPUT', 'Jenis kelamin pewaris tidak valid.')
    family = required(data, 'keluarga')
    for key in COUNTS:
        integer(required(family, key), key)
    for key in BOOLEANS:
        boolean(required(family, key), key)
    for key in ('ada_ahli_waris_lain', 'ada_sengketa_atau_kondisi_khusus', 'aset_milik_pewaris_terverifikasi'):
        boolean(required(data, key), key)
    if not data['aset_milik_pewaris_terverifikasi']:
        raise WarisanError('INCOMPLETE_DATA', 'Nilai bagian milik pewaris belum diverifikasi.')
    if family['jumlah_istri'] > 4 or family['jumlah_suami'] > 1 or (gender == 'laki_laki' and family['jumlah_suami']) or (gender == 'perempuan' and family['jumlah_istri']):
        raise WarisanError('INVALID_INPUT', 'Pasangan tidak konsisten dengan jenis kelamin atau batas jumlah.')
    for key in ('biaya_jenazah', 'kewajiban_lain_terverifikasi'):
        integer(required(data, key), key)
    for key, amount in [('aset', 'nilai_rupiah'), ('utang', 'nominal')]:
        entries = required(data, key)
        if not isinstance(entries, list):
            raise WarisanError('INVALID_INPUT', f'{key} harus berupa daftar.')
        seen = set()
        for item in entries:
            name = required(item, 'nama')
            if not isinstance(name, str) or not name.strip():
                raise WarisanError('INVALID_INPUT', f'Nama {key} tidak valid.')
            normalized = name.strip().casefold()
            if normalized in seen:
                raise WarisanError('INVALID_INPUT', f'Nama {key} duplikat: {name}.')
            seen.add(normalized)
            integer(required(item, amount), amount)
            if key == 'aset' and required(item, 'jenis') not in ('barang', 'uang', 'emas', 'piutang'):
                raise WarisanError('INVALID_INPUT', 'Jenis aset tidak didukung.')
    return True


def validate_scope(data, extended=False):
    validate_input(data)
    f = data['keluarga']
    reasons = []
    if data['ada_ahli_waris_lain']:
        reasons.append('Terdapat ahli waris lain di luar cakupan.')
    if data['ada_sengketa_atau_kondisi_khusus']:
        reasons.append('Terdapat sengketa atau kondisi khusus yang belum diselesaikan.')
    if f['jumlah_saudara_seayah'] or f['jumlah_saudara_seibu']:
        reasons.append('Penghalang dan pengaruh saudara seayah atau seibu belum dimodelkan dalam aturan aktif.')
    if not f['jumlah_anak_laki_laki'] and not extended:
        reasons.append('Tanpa anak laki-laki, residu/radd atau ayah sebagai ashabah belum didukung.')
        if f['jumlah_saudara_kandung']:
            reasons.append('Hak saudara kandung belum dapat ditentukan oleh aturan yang tersedia.')
    if extended and not f['jumlah_anak_laki_laki']:
        if f['jumlah_saudara_kandung'] or f['jumlah_saudara_seayah'] or f['jumlah_saudara_seibu']:
            reasons.append('Pengaruh saudara tanpa anak laki-laki belum tervalidasi.')
        if not f['ayah_hidup'] and not f['jumlah_anak_perempuan']:
            reasons.append('Tidak terdapat penerima sisa atau radd yang didukung.')
    return {'status': 'OUT_OF_SCOPE' if reasons else 'SUPPORTED', 'reasons': reasons}


def calculate_net_estate(data):
    assets = sum(a['nilai_rupiah'] for a in data['aset'])
    debts = sum(d['nominal'] for d in data['utang'])
    obligations = debts + data['biaya_jenazah'] + data['kewajiban_lain_terverifikasi']
    return {'total_harta': assets, 'total_utang': debts, 'biaya_jenazah': data['biaya_jenazah'],
            'kewajiban_lain_terverifikasi': data['kewajiban_lain_terverifikasi'],
            'harta_bersih': max(0, assets - obligations), 'kewajiban_belum_terlunasi': max(0, obligations - assets)}


def build_rdf_facts(data, case_uri, extended=False):
    JenaService._validate_case(case_uri)
    validate_input(data)
    if validate_scope(data, extended=extended)['status'] != 'SUPPORTED':
        raise WarisanError('OUT_OF_SCOPE', 'Kasus tidak memenuhi cakupan.')
    g, case, f = Graph(), URIRef(case_uri), data['keluarga']
    g.add((case, RDF.type, K.KasusWarisDalamCakupan))
    if extended:
        g.add((case, K.faktaKeluargaLengkap, Literal(True, datatype=XSD.boolean)))
        siblings = sum(f[key] for key in ('jumlah_saudara_kandung', 'jumlah_saudara_seayah', 'jumlah_saudara_seibu'))
        g.add((case, K.jumlahSaudaraRelevanIbu, Literal(siblings, datatype=XSD.nonNegativeInteger)))
    for key, prop in [('jumlah_istri', K.jumlahIstri), ('jumlah_suami', K.jumlahSuami), ('jumlah_anak_laki_laki', K.jumlahAnakLakiLaki), ('jumlah_anak_perempuan', K.jumlahAnakPerempuan), ('jumlah_saudara_kandung', K.jumlahSaudaraKandung)]:
        g.add((case, prop, Literal(f[key], datatype=XSD.nonNegativeInteger)))
    g.add((case, K.jumlahAnak, Literal(f['jumlah_anak_laki_laki'] + f['jumlah_anak_perempuan'], datatype=XSD.nonNegativeInteger)))
    for key, prop in [('ayah_hidup', K.ayahHidup), ('ibu_hidup', K.ibuHidup)]:
        g.add((case, prop, Literal(f[key], datatype=XSD.boolean)))
    for key, prop in [('biaya_jenazah', K.biayaJenazah), ('kewajiban_lain_terverifikasi', K.pengurangLainSah)]:
        g.add((case, prop, Literal(str(data[key]), datatype=XSD.decimal)))
    pewaris = URIRef(case_uri + ':pewaris')
    g.add((case, K.memilikiPewaris, pewaris))
    g.add((pewaris, RDF.type, K.Pewaris))
    g.add((pewaris, K.jenisKelaminPewaris, Literal(data['jenis_kelamin_pewaris'], datatype=XSD.string)))
    types = {'barang': K.Barang, 'uang': K.Uang, 'emas': K.Emas, 'piutang': K.Piutang}
    for i, asset in enumerate(data['aset']):
        node = URIRef(f'{case_uri}:aset:{i}')
        for triple in [(case, K.memilikiAset, node), (node, RDF.type, types[asset['jenis']]), (node, K.namaAset, Literal(asset['nama'], datatype=XSD.string)), (node, K.nilaiRupiah, Literal(str(asset['nilai_rupiah']), datatype=XSD.decimal))]:
            g.add(triple)
    for i, debt in enumerate(data['utang']):
        node = URIRef(f'{case_uri}:utang:{i}')
        g.add((case, K.memilikiUtang, node))
        g.add((node, RDF.type, K.Utang))
        g.add((node, K.nominalUtang, Literal(str(debt['nominal']), datatype=XSD.decimal)))
    return g


def resolve_inferred_shares(inferences, data):
    f = data['keluarga']
    classes = {row['class'][len(KBR):] for row in inferences if row.get('class', '').startswith(KBR)}
    # Check completeness/contradictions; fractions themselves come only from inferred classes.
    expected = {'AnakLakiLakiAshabah'}
    if f['jumlah_istri']:
        expected.add('BagianIstriSeperdelapan')
    if f['jumlah_suami']:
        expected.add('BagianSuamiSeperempat')
    if f['ibu_hidup']:
        expected.add('BagianIbuSeperenam')
    if f['ayah_hidup']:
        expected.add('BagianDasarAyahSeperenam')
    if f['jumlah_saudara_kandung']:
        expected.add('SaudaraKandungTerhalangOlehAnakLakiLaki')
    known = set(FIXED) | {'AnakLakiLakiAshabah', 'SaudaraKandungTerhalangOlehAnakLakiLaki'}
    if (classes & known) - expected:
        raise WarisanError('INFERENCE_CONFLICT', f'Inferensi tidak konsisten: {sorted((classes & known) - expected)}')
    missing = expected - classes
    if missing:
        raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Inferensi diperlukan tidak tersedia: {sorted(missing)}')
    counts = {'Istri': f['jumlah_istri'], 'Suami': f['jumlah_suami'], 'Ibu': int(f['ibu_hidup']), 'Ayah': int(f['ayah_hidup']), 'Anak perempuan': f['jumlah_anak_perempuan']}
    shares = []
    for cls in sorted(classes & set(FIXED)):
        heir, fraction, code = FIXED[cls]
        if not any(row.get('class') == KBR + cls and row.get('code') == code and row.get('kodeAyat') for row in inferences):
            raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Metadata {code} tidak tersedia.')
        shares.append({'ahli_waris': heir, 'jumlah': counts[heir], 'bagian': fraction, 'aturan': code})
    for cls, code in [('AnakLakiLakiAshabah', 'WR07'), ('SaudaraKandungTerhalangOlehAnakLakiLaki', 'WR08')]:
        if cls in classes and not any(row.get('class') == KBR + cls and row.get('code') == code and row.get('kodeAyat') for row in inferences):
            raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Metadata {code} tidak tersedia.')
    return shares


def calculate_fixed_shares(shares):
    return sum((s['bagian'] for s in shares), Fraction())


def adjust_aul(shares):
    total = sum(shares, Fraction())
    if total <= 1:
        raise ValueError('Aul memerlukan total pecahan melebihi satu.')
    return [share / total for share in shares]


def distribute_residue(shares, inferences, data):
    fixed = calculate_fixed_shares(shares)
    if fixed >= 1:
        raise WarisanError('OUT_OF_SCOPE', 'Total bagian tetap memerlukan evaluasi aul atau tidak menyisakan ashabah.')
    f = data['keluarga']
    boys, girls = f['jumlah_anak_laki_laki'], f['jumlah_anak_perempuan']
    if not any(row.get('class') == KBR + 'AnakLakiLakiAshabah' and row.get('code') == 'WR07' for row in inferences):
        raise WarisanError('INSUFFICIENT_KNOWLEDGE', 'Inferensi ashabah WR07 tidak tersedia.')
    weight, residue = 2 * boys + girls, 1 - fixed
    if boys:
        shares.append({'ahli_waris': 'Anak laki-laki', 'jumlah': boys, 'bagian': residue * Fraction(2 * boys, weight), 'bagian_awal': Fraction(), 'aturan': 'WR07'})
    if girls:
        shares.append({'ahli_waris': 'Anak perempuan', 'jumlah': girls, 'bagian': residue * Fraction(girls, weight), 'bagian_awal': Fraction(), 'aturan': 'WR07'})
    return shares


def calculate_nominal_distribution(net_estate, shares):
    individuals = []
    for group in shares:
        per = group['bagian'] / group['jumlah']
        for i in range(group['jumlah']):
            exact = per * net_estate
            floor = exact.numerator // exact.denominator
            individuals.append({'group': group, 'index': i + 1, 'floor': floor, 'remainder': exact - floor, 'exact': exact})
    if sum((g['bagian'] for g in shares), Fraction()) != 1:
        raise WarisanError('INSUFFICIENT_KNOWLEDGE', 'Total pecahan bukan satu.')
    remaining = net_estate - sum(p['floor'] for p in individuals)
    for p in sorted(individuals, key=lambda p: (-p['remainder'], p['group']['ahli_waris'], p['index']))[:remaining]:
        p['floor'] += 1
    result = []
    for group in shares:
        members = [p for p in individuals if p['group'] is group]
        amounts = [p['floor'] for p in members]
        result.append({'ahli_waris': group['ahli_waris'], 'jumlah': group['jumlah'], 'bagian_total': str(group['bagian']),
                       'bagian_awal': str(group.get('bagian_awal', group['bagian'])),
                       'bagian_per_orang': str(group['bagian'] / group['jumlah']), 'nominal_per_orang': amounts[0] if len(set(amounts)) == 1 else None,
                       'nominal_individual': amounts, 'nominal_total': sum(amounts), 'aturan': group['aturan'],
                       'penyesuaian_pembulatan': [p['floor'] - (p['exact'].numerator // p['exact'].denominator) for p in members]})
    return result


def validate_distribution(result):
    return sum(x['nominal_total'] for x in result['pembagian']) == result['harta_bersih'] and sum((Fraction(x['bagian_total']) for x in result['pembagian']), Fraction()) == 1


def verify_snapshot(service, case_uri, facts):
    """Detect changes to case scalar facts before and after stage two."""
    subject = URIRef(case_uri)
    predicates = {p for s, p, o in facts if s == subject and isinstance(o, Literal)}
    values = ' '.join(p.n3() for p in sorted(predicates, key=str))
    query = f'SELECT ?p ?o WHERE {{ VALUES ?p {{ {values} }} {subject.n3()} ?p ?o }}'
    rows = service.execute_query(query)['results']['bindings']
    actual = {(r['p']['value'], r['o']['value'], r['o'].get('datatype')) for r in rows}
    expected = {(str(p), str(o), str(o.datatype) if o.datatype else None) for s, p, o in facts if s == subject and p in predicates}
    if actual != expected:
        raise WarisanError('INFERENCE_CONFLICT', 'Fakta kasus berubah selama reasoning; snapshot tidak valid.')


def resolve_extended(service, case_uri, data, facts, stage1):
    """Stage two: fractions are computed in Python, eligibility in Jena."""
    f = data['keluarga']
    sons, daughters = f['jumlah_anak_laki_laki'], f['jumlah_anak_perempuan']
    children = sons + daughters
    classes = {r.get('class', '')[len(KBR):] for r in stage1 if r.get('class', '').startswith(KBR)}
    needed = set()
    if f['jumlah_istri']:
        needed.add('BagianIstriSeperdelapan' if children else 'BagianIstriSeperempat')
    if f['jumlah_suami']:
        needed.add('BagianSuamiSeperempat' if children else 'BagianSuamiSetengah')
    if f['ibu_hidup']:
        if children:
            needed.add('BagianIbuSeperenam')
        elif f['ayah_hidup'] and f['jumlah_suami']:
            needed.add('IbuSepertigaSisaSuami')
        elif f['ayah_hidup'] and f['jumlah_istri']:
            needed.add('IbuSepertigaSisaIstri')
        else:
            needed.add('BagianIbuSepertiga')
    if f['ayah_hidup'] and children:
        needed.add('BagianDasarAyahSeperenam')
    if f['ayah_hidup'] and not sons:
        needed.add('AyahPenerimaSisa')
    if sons:
        needed.add('AnakLakiLakiAshabah')
    if daughters and not sons:
        needed.add('BagianAnakPerempuanTunggal' if daughters == 1 else 'BagianAnakPerempuanDuaPertiga')
    if f['jumlah_saudara_kandung'] and sons:
        needed.add('SaudaraKandungTerhalangOlehAnakLakiLaki')
    if f['jumlah_saudara_kandung'] and f['ayah_hidup']:
        needed.add('SaudaraKandungTerhalangOlehAyah')
    if not sons and not f['ayah_hidup']:
        needed.add('TidakAdaAshabahTercakup')
    known = set(FIXED) | {'BagianIbuSepertiga', 'IbuSepertigaSisaSuami', 'IbuSepertigaSisaIstri',
                           'AyahPenerimaSisa', 'AnakLakiLakiAshabah', 'SaudaraKandungTerhalangOlehAyah',
                           'SaudaraKandungTerhalangOlehAnakLakiLaki', 'TidakAdaAshabahTercakup'}
    if classes & known - needed:
        raise WarisanError('INFERENCE_CONFLICT', f'Inferensi tidak konsisten: {sorted(classes & known - needed)}')
    if needed - classes:
        raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Inferensi diperlukan tidak ada: {sorted(needed - classes)}')
    for cls in needed:
        if not any(r.get('class') == KBR + cls and r.get('code') and r.get('kodeAyat') for r in stage1):
            raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Metadata inferensi {cls} tidak ada.')
    counts = {'Istri': f['jumlah_istri'], 'Suami': f['jumlah_suami'], 'Ibu': int(f['ibu_hidup']),
              'Ayah': int(f['ayah_hidup']), 'Anak perempuan': daughters}
    shares = []
    for cls in sorted(classes & set(FIXED)):
        name, fraction, code = FIXED[cls]
        shares.append({'ahli_waris': name, 'jumlah': counts[name], 'bagian': fraction, 'aturan': code})
    if 'BagianIbuSepertiga' in classes:
        shares.append({'ahli_waris': 'Ibu', 'jumlah': 1, 'bagian': Fraction(1, 3), 'aturan': 'WR11'})
    if classes & {'IbuSepertigaSisaSuami', 'IbuSepertigaSisaIstri'}:
        spouse = sum((x['bagian'] for x in shares if x['ahli_waris'] in ('Suami', 'Istri')), Fraction())
        shares.append({'ahli_waris': 'Ibu', 'jumlah': 1, 'bagian': (1-spouse)/3, 'aturan': 'WR16'})
    fixed = calculate_fixed_shares(shares)
    for share in shares:
        share['bagian_awal'] = share['bagian']
    verify_snapshot(service, case_uri, facts)
    case = URIRef(case_uri)
    second = Graph()
    second.add((case, K.bagianTetapSelesai, Literal(True, datatype=XSD.boolean)))
    second.add((case, K.pembilangBagianTetap, Literal(fixed.numerator, datatype=XSD.nonNegativeInteger)))
    second.add((case, K.penyebutBagianTetap, Literal(fixed.denominator, datatype=XSD.nonNegativeInteger)))
    service.insert_facts(second)
    stage2 = service.get_inferences(case_uri)
    verify_snapshot(service, case_uri, facts + second)
    cls2 = {r.get('class', '')[len(KBR):] for r in stage2 if r.get('class', '').startswith(KBR)}
    if classes & known != cls2 & known:
        raise WarisanError('INFERENCE_CONFLICT', 'Inferensi awal berubah antara tahap satu dan tahap dua.')
    aul, radd = 'AulLayak' in cls2, 'RaddLayak' in cls2
    adjustment_classes = {'AulLayak', 'RaddLayak', 'PenerimaRaddIbu', 'PenerimaRaddAnakPerempuan'}
    for cls in adjustment_classes & cls2:
        if not any(r.get('class') == KBR + cls and r.get('code') and r.get('kodeAyat') for r in stage2):
            raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Metadata inferensi {cls} tidak ada.')
    if (aul and (radd or fixed <= 1)) or (radd and (fixed >= 1 or 'TidakAdaAshabahTercakup' not in cls2 or sons or f['ayah_hidup'])):
        raise WarisanError('INFERENCE_CONFLICT', 'Hasil kelayakan aul/radd bertentangan.')
    if ('PenerimaRaddIbu' in cls2 and (not radd or 'BagianIbuSeperenam' not in classes)) or (
        'PenerimaRaddAnakPerempuan' in cls2 and (not radd or not ({'BagianAnakPerempuanTunggal', 'BagianAnakPerempuanDuaPertiga'} & classes))
    ):
        raise WarisanError('INFERENCE_CONFLICT', 'Penerima radd tidak konsisten dengan bagian awal.')
    if fixed > 1:
        if not aul:
            raise WarisanError('INSUFFICIENT_KNOWLEDGE', 'Kelayakan aul tidak disimpulkan Jena.')
        for share, fraction in zip(shares, adjust_aul([x['bagian'] for x in shares])):
            share['bagian'] = fraction
        method = 'aul'
    elif fixed < 1 and sons:
        distribute_residue(shares, stage1, data)
        method = 'furudh_ashabah'
    elif fixed < 1 and 'AyahPenerimaSisa' in classes:
        father = next((x for x in shares if x['ahli_waris'] == 'Ayah'), None)
        if father:
            father['bagian'] += 1 - fixed
            father['aturan'] = 'WR06+WR12'
        else:
            shares.append({'ahli_waris': 'Ayah', 'jumlah': 1, 'bagian': 1-fixed, 'bagian_awal': Fraction(), 'aturan': 'WR12'})
        method = 'furudh_ashabah'
    elif fixed < 1:
        if not radd:
            raise WarisanError('OUT_OF_SCOPE', 'Kelayakan radd atau penerima sisa tidak disimpulkan.')
        eligible = []
        for s in shares:
            if s['ahli_waris'] == 'Ibu' and 'PenerimaRaddIbu' in cls2:
                eligible.append(s)
            if s['ahli_waris'] == 'Anak perempuan' and 'PenerimaRaddAnakPerempuan' in cls2:
                eligible.append(s)
        if (not eligible or ('PenerimaRaddAnakPerempuan' not in cls2 and daughters)
                or (f['ibu_hidup'] and 'PenerimaRaddIbu' not in cls2)):
            raise WarisanError('INSUFFICIENT_KNOWLEDGE', 'Penerima radd belum disimpulkan secara lengkap.')
        base = sum((s['bagian'] for s in eligible), Fraction())
        for s in eligible:
            s['bagian'] += (1-fixed) * s['bagian'] / base
        method = 'radd'
    else:
        method = 'furudh'
    return shares, stage2, fixed, method


def calculate_inheritance(data, jena_service=None, extended=False):
    service = jena_service or JenaService()
    case_uri = 'urn:hikmah:case:' + uuid.uuid4().hex
    inserted = False
    result = None
    try:
        validate_input(data)
        scope = validate_scope(data, extended=extended)
        if scope['status'] != 'SUPPORTED':
            return {'status': 'OUT_OF_SCOPE', 'reasons': scope['reasons']}
        estate = calculate_net_estate(data)
        if estate['harta_bersih'] == 0:
            return {'status': 'NO_DISTRIBUTABLE_ESTATE', **estate, 'penjelasan': 'Kewajiban melebihi harta.' if estate['kewajiban_belum_terlunasi'] else 'Harta habis setelah kewajiban.'}
        if not service.check_connection():
            raise JenaConnectionError('Fuseki tidak mengembalikan ASK yang valid.')
        facts = build_rdf_facts(data, case_uri, extended=extended)
        # Cleanup is attempted even if the request timed out after the server inserted facts.
        inserted = True
        service.insert_facts(facts)
        inferences = service.get_inferences(case_uri)
        if extended:
            shares, inferences, fixed, method = resolve_extended(service, case_uri, data, facts, inferences)
        else:
            shares = resolve_inferred_shares(inferences, data)
            fixed = calculate_fixed_shares(shares)
            distribute_residue(shares, inferences, data)
            method = 'furudh_ashabah'
        distribution = calculate_nominal_distribution(estate['harta_bersih'], shares)
        f = data['keluarga']
        block_rules = sorted({x.get('code') for x in inferences if x.get('code') in ('WR08', 'WR13')})
        blocked = [{'ahli_waris': 'Saudara kandung', 'jumlah': f['jumlah_saudara_kandung'], 'nominal': 0,
                    'aturan': block_rules[0], 'aturan_penghalang': block_rules,
                    'alasan': 'Terhalang berdasarkan inferensi ' + ', '.join(block_rules) + '.'}] if block_rules else []
        metadata = [x for x in inferences if x.get('code', '').startswith('WR')]
        result = {'status': 'SUCCESS', **estate, 'case_uri': case_uri, 'metode_pembagian': method,
                  'aturan_aktif': sorted({x['code'] for x in metadata}), 'inferensi': metadata, 'pembagian': distribution,
                  'ahli_waris_terhalang': blocked, 'total_distribusi': sum(x['nominal_total'] for x in distribution),
                  'sisa_harta': estate['harta_bersih'] - sum(x['nominal_total'] for x in distribution),
                  'trace': ['Input dan cakupan tervalidasi.', f"Harta bersih: {estate['harta_bersih']} rupiah.",
                            'Inferensi Jena: ' + ', '.join(sorted({x['code'] for x in metadata})),
                            f'Bagian tetap awal: {fixed}; metode: {method}.',
                            'Pembulatan largest remainder; total distribusi diverifikasi.']}
        result['valid'] = validate_distribution(result)
        if not result['valid']:
            raise WarisanError('REASONING_ERROR', 'Validasi distribusi gagal.')
    except WarisanError as exc:
        result = {'status': exc.status, 'reasons': [exc.message]}
    except JenaConnectionError as exc:
        result = {'status': 'CONNECTION_ERROR', 'reasons': [str(exc)]}
    except JenaError as exc:
        result = {'status': 'REASONING_ERROR', 'reasons': [str(exc)]}
    except Exception as exc:
        result = {'status': 'REASONING_ERROR', 'reasons': [str(exc)]}
    finally:
        if inserted:
            try:
                service.delete_case(case_uri)
            except Exception as exc:
                result = {'status': 'REASONING_ERROR', 'reasons': [f'Pembersihan fakta gagal untuk {case_uri}: {exc}']}
    return result
