"""Perhitungan waris terbatas; kesimpulan hukum berasal dari Fuseki."""
from fractions import Fraction
import re
import uuid

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD
from engine.jena_service import JenaError, JenaConnectionError, JenaService, KBR

K = Namespace(KBR)
COUNTS = ('jumlah_istri', 'jumlah_suami', 'jumlah_anak_laki_laki', 'jumlah_anak_perempuan',
          'jumlah_saudara_kandung', 'jumlah_saudara_seayah', 'jumlah_saudara_seibu')
BOOLEANS = ('ayah_hidup', 'ibu_hidup')

# Names are ontology classes, not final entitlements. The individual pathway is
# classification-only until global priority, legal policy and fractions are audited.
RELATION_CLASSES = {
    'istri': ('IstriPewaris', 'perempuan'), 'suami': ('SuamiPewaris', 'laki_laki'),
    'anak_laki_laki': ('AnakLakiLakiPewaris', 'laki_laki'),
    'anak_perempuan': ('AnakPerempuanPewaris', 'perempuan'),
    'ayah': ('AyahPewaris', 'laki_laki'), 'ibu': ('IbuPewaris', 'perempuan'),
    'saudara_kandung_laki_laki': ('SaudaraKandungLakiLaki', 'laki_laki'),
    'saudara_kandung_perempuan': ('SaudaraKandungPerempuan', 'perempuan'),
    'saudara_seayah_laki_laki': ('SaudaraSeayahLakiLaki', 'laki_laki'),
    'saudara_seayah_perempuan': ('SaudaraSeayahPerempuan', 'perempuan'),
    'saudara_seibu_laki_laki': ('SaudaraSeibuLakiLaki', 'laki_laki'),
    'saudara_seibu_perempuan': ('SaudaraSeibuPerempuan', 'perempuan'),
    'cucu_laki_laki_garis_putra': ('CucuLakiLakiDariAnakLakiLaki', 'laki_laki'),
    'cucu_perempuan_garis_putra': ('CucuPerempuanDariAnakLakiLaki', 'perempuan'),
    # Maternal-line grandchildren are *not* the paternal-line faraid classes.
    # The generic OWL class deliberately carries no final share metadata.
    'cucu_laki_laki_garis_putri': ('CucuDariAnakPerempuan', 'laki_laki'),
    'cucu_perempuan_garis_putri': ('CucuDariAnakPerempuan', 'perempuan'),
    'kakek_dari_ayah': ('KakekDariAyah', 'laki_laki'),
    'nenek_dari_ayah': ('NenekDariAyah', 'perempuan'),
    'nenek_dari_ibu': ('NenekDariIbu', 'perempuan'),
    'ahli_waris_pengganti_khi': ('AhliWarisPenggantiKHI', None),
}
CASE_COUNTS = ('jumlahAnak', 'jumlahAnakLakiLaki', 'jumlahAnakPerempuan',
               'jumlahIstri', 'jumlahSuami',
               'jumlahCucuLakiLakiGarisPutra', 'jumlahCucuPerempuanGarisPutra',
               'jumlahSaudaraKandungLakiLaki', 'jumlahSaudaraKandungPerempuan',
               'jumlahSaudaraSeayahLakiLaki', 'jumlahSaudaraSeayahPerempuan',
               'jumlahSaudaraSeibuTotal', 'jumlahNenekPenerimaLayak')
CASE_FLAGS = ('faktaSilsilahLengkap', 'ayahHidup', 'ibuHidup', 'kakekDariAyahHidup',
              'kondisiNenekSudahDiverifikasi', 'kondisiKakekSudahDiverifikasi',
              'kondisiGenerasiCucuTerverifikasi', 'adaHartaBersama',
               'adaWasiatTerverifikasi', 'kebijakanFikihSunniKlasik')
CORE_REQUIRED = ('jumlahAnak', 'jumlahAnakLakiLaki', 'jumlahAnakPerempuan',
                 'jumlahIstri', 'jumlahSuami', 'jumlahCucuLakiLakiGarisPutra',
                 'jumlahCucuPerempuanGarisPutra', 'jumlahSaudaraKandungLakiLaki',
                 'jumlahSaudaraKandungPerempuan', 'jumlahSaudaraSeayahLakiLaki',
                 'jumlahSaudaraSeayahPerempuan', 'jumlahSaudaraSeibuTotal',
                 'ayahHidup', 'ibuHidup', 'kakekDariAyahHidup',
                 'adaHartaBersama', 'adaWasiatTerverifikasi')
ID_PATTERN = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,63}\Z')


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
    """Validate operational boundaries only; Jena decides legal coverage.

    ``extended`` is retained for API compatibility but no longer selects a
    different set of faraid branches in Python.
    """
    validate_input(data)
    reasons = []
    if data['ada_ahli_waris_lain']:
        reasons.append('Terdapat ahli waris lain di luar cakupan.')
    if data['ada_sengketa_atau_kondisi_khusus']:
        reasons.append('Terdapat sengketa atau kondisi khusus yang belum diselesaikan.')
    family = data['keluarga']
    if family['jumlah_saudara_seayah'] or family['jumlah_saudara_seibu']:
        reasons.append('Format agregat tidak memuat identitas/jenis kelamin saudara seayah atau seibu; gunakan input individual.')
    # Backward-compatible boundary for the legacy aggregate endpoint. It is an
    # input-profile gate only; all supported legal decisions still come from KB.
    if not extended and not family['jumlah_anak_laki_laki']:
        reasons.append('Profil agregat legacy tanpa anak laki-laki tidak cukup rinci; gunakan mode extended/individual.')
    if extended and not family['jumlah_anak_laki_laki'] and family['jumlah_saudara_kandung']:
        reasons.append('Format agregat tidak memuat jenis kelamin saudara kandung; gunakan input individual.')
    if (extended and not family['jumlah_anak_laki_laki'] and not family['jumlah_anak_perempuan']
            and not family['ayah_hidup'] and not family['jumlah_saudara_kandung']):
        reasons.append('Profil agregat tidak merekam penerima sisa untuk komposisi ini; gunakan input individual.')
    return {'status': 'OUT_OF_SCOPE' if reasons else 'SUPPORTED', 'reasons': reasons}


def calculate_net_estate(data):
    assets = sum(a['nilai_rupiah'] for a in data['aset'])
    debts = sum(d['nominal'] for d in data['utang'])
    obligations = debts + data['biaya_jenazah'] + data['kewajiban_lain_terverifikasi']
    return {'total_harta': assets, 'total_utang': debts, 'biaya_jenazah': data['biaya_jenazah'],
            'kewajiban_lain_terverifikasi': data['kewajiban_lain_terverifikasi'],
            'harta_bersih': max(0, assets - obligations), 'kewajiban_belum_terlunasi': max(0, obligations - assets)}


DECISION_KINDS = {
    'FIXED', 'REMAINDER_FRACTION', 'RESIDUE_WEIGHTED', 'RESIDUE_SINGLE',
    'AUL', 'RADD', 'RADD_RECIPIENT', 'RADD_EXCLUDED', 'BLOCKED',
}


def _one_metadata(rows, field, required=False):
    values = {row.get(field) for row in rows if row.get(field) not in (None, '')}
    if len(values) > 1:
        raise WarisanError('INFERENCE_CONFLICT', f'Metadata {field} bertentangan.')
    if required and not values:
        raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Metadata {field} tidak tersedia.')
    return next(iter(values)) if values else None


def parse_kb_decisions(rows, inferred_classes=None, relative=False, policy='KHI_REVIEW'):
    """Parse only standardized FINAL decisions authored in the ontology.

    No class name or rule code is interpreted here.  Python understands only
    the decision vocabulary (fixed, residue, aul, radd and blocked) and rejects
    incomplete/conflicting metadata.
    """
    inferred_classes = inferred_classes or {r.get('class') for r in rows}
    selected = [r for r in rows if r.get('decisionStatus') == 'FINAL' and
                r.get('decisionPolicy', policy) == policy]
    grouped = {}
    for row in selected:
        key = (row.get('relative'), row.get('class')) if relative else row.get('class')
        grouped.setdefault(key, []).append(row)
    decisions = []
    for key, matches in grouped.items():
        cls = _one_metadata(matches, 'class', required=True)
        kind = _one_metadata(matches, 'decisionType', required=True)
        if kind not in DECISION_KINDS:
            raise WarisanError('INFERENCE_CONFLICT', f'Jenis keputusan KB tidak dikenal: {kind}.')
        requires = _one_metadata(matches, 'requires')
        if requires and requires not in inferred_classes:
            continue
        code = _one_metadata(matches, 'code', required=True)
        source_rows = [row for row in matches if row.get('kodeAyat') or row.get('source') or
                       row.get('dasarHukumKHI') or row.get('dasarHukumSunnah') or row.get('dasarHukumFikih')]
        if not source_rows:
            raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Keputusan {cls} tidak memiliki sumber hukum.')
        roles = {row.get('role') for row in matches if row.get('role')}
        if not relative and len(roles) > 1:
            raise WarisanError('INFERENCE_CONFLICT', 'Metadata role keputusan kasus bertentangan.')
        decision = {
            'class': cls, 'kind': kind, 'code': code,
            'group': _one_metadata(matches, 'groupId'),
            'pool': _one_metadata(matches, 'poolId'),
            'role': next(iter(roles)) if len(roles) == 1 else None,
            'roles': roles,
            'label': _one_metadata(matches, 'recipientLabel') or _one_metadata(matches, 'penerima'),
            'requires': requires,
            'sources': sorted({row.get('kodeAyat') or row.get('source') or
                                row.get('dasarHukumKHI') or row.get('dasarHukumSunnah') or row.get('dasarHukumFikih')
                               for row in source_rows}),
        }
        if relative:
            decision['relative'] = _one_metadata(matches, 'relative', required=True)
        if kind in {'FIXED', 'REMAINDER_FRACTION'}:
            try:
                decision['fraction'] = Fraction(int(_one_metadata(matches, 'pembilang', True)),
                                                int(_one_metadata(matches, 'penyebut', True)))
                if not 0 < decision['fraction'] <= 1:
                    raise ValueError('pecahan di luar rentang')
            except (ValueError, TypeError, ZeroDivisionError) as exc:
                raise WarisanError('INFERENCE_CONFLICT', f'Pecahan keputusan {cls} tidak valid.') from exc
        if kind == 'RESIDUE_WEIGHTED':
            try:
                decision['weight'] = int(_one_metadata(matches, 'decisionWeight', True))
                if decision['weight'] <= 0:
                    raise ValueError('bobot nonpositif')
            except (ValueError, TypeError) as exc:
                raise WarisanError('INFERENCE_CONFLICT', f'Bobot keputusan {cls} tidak valid.') from exc
        if not relative and kind in {'FIXED', 'REMAINDER_FRACTION', 'RESIDUE_WEIGHTED',
                                      'RESIDUE_SINGLE', 'RADD_EXCLUDED', 'BLOCKED'}:
            try:
                decision['count'] = int(_one_metadata(matches, 'jumlahPenerima', True))
                if decision['count'] <= 0:
                    raise ValueError('jumlah penerima nonpositif')
            except (ValueError, TypeError) as exc:
                raise WarisanError('INFERENCE_CONFLICT', f'Jumlah penerima {cls} tidak valid.') from exc
        if kind not in {'AUL', 'RADD'} and not decision.get('group'):
            raise WarisanError('INSUFFICIENT_KNOWLEDGE', f'Identitas kelompok keputusan {cls} hilang.')
        decisions.append(decision)
    return decisions


def serialize_kb_decisions(decisions, case_uri=None):
    """Expose an auditable, backend-neutral trace of every final KB decision."""
    prefix = case_uri + ':kerabat:' if case_uri else None
    result = []
    for decision in decisions:
        item = {
            'decision_class': decision['class'],
            'eligibility': 'BLOCKED' if decision['kind'] == 'BLOCKED' else
                           'EXCLUDED_FROM_RADD' if decision['kind'] == 'RADD_EXCLUDED' else
                           'ADJUSTMENT' if decision['kind'] in {'AUL', 'RADD', 'RADD_RECIPIENT'} else 'ENTITLED',
            'share_type': decision['kind'], 'group_id': decision.get('group'),
            'source_rule': decision['code'], 'sources': decision['sources'],
            'decision_status': 'FINAL',
        }
        if decision.get('relative'):
            item['relative_id'] = (decision['relative'][len(prefix):]
                                   if prefix and decision['relative'].startswith(prefix)
                                   else decision['relative'])
        if decision.get('fraction') is not None:
            item['numerator'] = decision['fraction'].numerator
            item['denominator'] = decision['fraction'].denominator
        if decision.get('weight') is not None:
            item['weight'] = decision['weight']
            item['residue_pool'] = decision.get('pool')
        result.append(item)
    return sorted(result, key=lambda item: (item.get('relative_id', ''), item['decision_class']))


def knowledge_fraction(rows, cls, expected_code, expected_recipient=None):
    """Compatibility adapter that reads (never invents) OWL fraction metadata."""
    matches = [row for row in rows if row.get('class') == KBR + cls and
               row.get('code') == expected_code and row.get('kodeAyat')]
    values = set()
    for row in matches:
        try:
            fraction = Fraction(int(row['pembilang']), int(row['penyebut']))
            if not 0 < fraction <= 1:
                raise ValueError('pecahan di luar rentang')
            values.add((row['penerima'], fraction))
        except (KeyError, ValueError, TypeError, ZeroDivisionError) as exc:
            raise WarisanError('INFERENCE_CONFLICT', f'Metadata bagian {cls} tidak valid.') from exc
    if len(values) != 1:
        raise WarisanError('INFERENCE_CONFLICT' if values else 'INSUFFICIENT_KNOWLEDGE',
                           f'Metadata bagian {cls} hilang atau bertentangan.')
    recipient, fraction = values.pop()
    if expected_recipient is not None and recipient != expected_recipient:
        raise WarisanError('INFERENCE_CONFLICT', 'Penerima metadata tidak sesuai dengan kontrak pemanggil.')
    return recipient, fraction


def validate_individual_input(data):
    """Do not synthesize IDs, counts, lineage, missing booleans or negative facts."""
    if required(data, 'jenis_kelamin_pewaris') not in ('laki_laki', 'perempuan'):
        raise WarisanError('INVALID_INPUT', 'Jenis kelamin pewaris tidak valid.')
    for key in ('ada_ahli_waris_lain', 'ada_sengketa_atau_kondisi_khusus', 'aset_milik_pewaris_terverifikasi'):
        boolean(required(data, key), key)
    for key in ('biaya_jenazah', 'kewajiban_lain_terverifikasi'):
        integer(required(data, key), key)
    if not data['aset_milik_pewaris_terverifikasi']:
        raise WarisanError('INCOMPLETE_DATA', 'Kepemilikan aset belum diverifikasi.')
    for key, amount in (('aset', 'nilai_rupiah'), ('utang', 'nominal')):
        entries = required(data, key)
        if not isinstance(entries, list):
            raise WarisanError('INVALID_INPUT', f'{key} harus daftar.')
        names = set()
        for item in entries:
            name = required(item, 'nama')
            if not isinstance(name, str) or not name.strip() or name.casefold() in names:
                raise WarisanError('INVALID_INPUT', f'Nama {key} kosong atau duplikat.')
            names.add(name.casefold())
            integer(required(item, amount), amount)
            if key == 'aset' and required(item, 'jenis') not in ('barang', 'uang', 'emas', 'piutang'):
                raise WarisanError('INVALID_INPUT', 'Jenis aset tidak didukung.')
    relatives = required(data, 'ahli_waris')
    if not isinstance(relatives, list) or not relatives:
        raise WarisanError('INCOMPLETE_DATA', 'Daftar individual ahli waris diperlukan.')
    ids = set()
    for person in relatives:
        identifier = required(person, 'id')
        if not isinstance(identifier, str) or not ID_PATTERN.fullmatch(identifier) or identifier in ids:
            raise WarisanError('INVALID_INPUT', 'ID kerabat tidak unik atau tidak valid.')
        ids.add(identifier)
        relation = required(person, 'hubungan')
        if relation not in RELATION_CLASSES:
            raise WarisanError('OUT_OF_SCOPE', f'Hubungan {relation} belum dimodelkan.')
        gender = required(person, 'jenis_kelamin')
        if gender not in ('laki_laki', 'perempuan') or (RELATION_CLASSES[relation][1] and gender != RELATION_CLASSES[relation][1]):
            raise WarisanError('INVALID_INPUT', 'Jenis kelamin kerabat tidak konsisten.')
        for key in ('hidup_saat_pewaris_wafat', 'hubungan_keluarga_terverifikasi', 'penghalang_waris'):
            boolean(required(person, key), key)
        if 'generasi' in person:
            integer(person['generasi'], 'generasi')
        if relation.startswith('cucu_'):
            if required(person, 'generasi') != 2:
                raise WarisanError('NEEDS_EXPERT_REVIEW', 'Cucu beda generasi belum memiliki kebijakan prioritas yang tervalidasi.')
            parent = required(person, 'melalui_anak_id')
            if not isinstance(parent, str) or not ID_PATTERN.fullmatch(parent):
                raise WarisanError('INCOMPLETE_DATA', 'Jalur melalui anak laki-laki harus memiliki ID orang tua terverifikasi.')
            if parent == identifier:
                raise WarisanError('INFERENCE_CONFLICT', 'Cucu tidak boleh menjadi orang tuanya sendiri.')
    facts = data.get('fakta_kasus', {})
    if not isinstance(facts, dict) or set(facts) - set(CASE_COUNTS + CASE_FLAGS):
        raise WarisanError('INVALID_INPUT', 'Fakta kasus tidak dikenal.')
    for key, value in facts.items():
        (integer if key in CASE_COUNTS else boolean)(value, key)
    # If the caller asserts a complete lineage, contradictory counts must not
    # trigger a candidate conclusion. Never fill in missing counts ourselves.
    if facts.get('faktaSilsilahLengkap') is True:
        living = [p for p in relatives if p['hidup_saat_pewaris_wafat'] and
                  p['hubungan_keluarga_terverifikasi'] and not p['penghalang_waris']]
        counted = {
            'jumlahAnakLakiLaki': ('anak_laki_laki',),
            'jumlahAnakPerempuan': ('anak_perempuan',),
            'jumlahAnak': ('anak_laki_laki', 'anak_perempuan'),
            'jumlahCucuLakiLakiGarisPutra': ('cucu_laki_laki_garis_putra',),
            'jumlahCucuPerempuanGarisPutra': ('cucu_perempuan_garis_putra',),
            'jumlahSaudaraKandungLakiLaki': ('saudara_kandung_laki_laki',),
            'jumlahSaudaraKandungPerempuan': ('saudara_kandung_perempuan',),
            'jumlahSaudaraSeayahLakiLaki': ('saudara_seayah_laki_laki',),
            'jumlahSaudaraSeayahPerempuan': ('saudara_seayah_perempuan',),
            'jumlahSaudaraSeibuTotal': ('saudara_seibu_laki_laki','saudara_seibu_perempuan'),
            'jumlahIstri': ('istri',), 'jumlahSuami': ('suami',),
        }
        for key, relations in counted.items():
            if key in facts and facts[key] != sum(p['hubungan'] in relations for p in living):
                raise WarisanError('INFERENCE_CONFLICT', f'{key} bertentangan dengan daftar kerabat hidup terverifikasi.')
        for key, relation in [('ayahHidup', 'ayah'), ('ibuHidup', 'ibu'),
                              ('kakekDariAyahHidup', 'kakek_dari_ayah')]:
            if key in facts and facts[key] != any(p['hubungan'] == relation for p in living):
                raise WarisanError('INFERENCE_CONFLICT', f'{key} bertentangan dengan daftar kerabat.')
    if facts.get('kebijakanFikihSunniKlasik') is True and data.get('kebijakan_hukum') != 'SUNNI_KLASIK_REVIEW':
        raise WarisanError('NEEDS_EXPERT_REVIEW', 'Pilihan fikih klasik memerlukan kebijakan eksplisit.')
    if data.get('kebijakan_hukum', 'KHI_REVIEW') not in ('KHI_REVIEW', 'KHI_PASAL185_REVIEW', 'SUNNI_KLASIK_REVIEW', 'SUNNI_JUMHUR_RADD'):
        raise WarisanError('INVALID_INPUT', 'Kebijakan hukum tidak dikenal.')
    if data.get('kebijakan_hukum') == 'KHI_PASAL185_REVIEW' and not any(
            p['hubungan'].startswith('cucu_') for p in relatives):
        raise WarisanError('INVALID_INPUT', 'Pilihan KHI Pasal 185 hanya dipakai untuk cucu yang tercatat.')
    if any(p['hubungan'].endswith('_garis_putri') for p in relatives) and data.get('kebijakan_hukum') not in (
            'KHI_PASAL185_REVIEW', 'SUNNI_KLASIK_REVIEW'):
        raise WarisanError('NEEDS_EXPERT_REVIEW', 'Cucu melalui putri memerlukan pilihan kebijakan hukum eksplisit (KHI 185 atau faraid klasik).')
    for person in relatives:
        if person['hubungan'].startswith('cucu_'):
            parent = next((p for p in relatives if p['id'] == person['melalui_anak_id']), None)
            # A deceased son is an explicit node, not an eligible candidate. An
            # unrecorded intermediary cannot establish the asserted lineage.
            expected_parent = 'anak_perempuan' if person['hubungan'].endswith('_garis_putri') else 'anak_laki_laki'
            if parent is None or parent['hubungan'] != expected_parent or not parent['hubungan_keluarga_terverifikasi']:
                raise WarisanError('INCOMPLETE_DATA', 'Orang tua penghubung cucu harus tercatat sebagai anak pewaris pada garis yang tepat dan terverifikasi.')
    if len([p for p in relatives if p['hubungan'] == 'ayah']) > 1 or len([p for p in relatives if p['hubungan'] == 'ibu']) > 1:
        raise WarisanError('INFERENCE_CONFLICT', 'Ayah atau ibu biologis tercatat lebih dari satu.')
    husbands = [p for p in relatives if p['hubungan'] == 'suami']
    wives = [p for p in relatives if p['hubungan'] == 'istri']
    if (len(husbands) > 1 or len(wives) > 4 or
            (data['jenis_kelamin_pewaris'] == 'laki_laki' and husbands) or
            (data['jenis_kelamin_pewaris'] == 'perempuan' and wives)):
        raise WarisanError('INVALID_INPUT', 'Pasangan tidak konsisten dengan jenis kelamin pewaris atau batas jumlah.')


def build_individual_facts(data, case_uri):
    """Only asserted evidence enters Jena; no inferred share is inserted."""
    JenaService._validate_case(case_uri)
    validate_individual_input(data)
    g, case = Graph(), URIRef(case_uri)
    g.add((case, RDF.type, K.KasusWarisan))
    values = data.get('fakta_kasus', {})
    if (values.get('faktaSilsilahLengkap') is True and
            data.get('kebijakan_hukum', 'KHI_REVIEW') in ('KHI_REVIEW', 'SUNNI_JUMHUR_RADD') and
            not data['ada_ahli_waris_lain'] and not data['ada_sengketa_atau_kondisi_khusus']):
        g.add((case, RDF.type, K.KasusWarisDalamCakupan))
        g.add((case, K.faktaKeluargaLengkap, Literal(True, datatype=XSD.boolean)))
    g.add((case, K.memilikiPewaris, URIRef(case_uri + ':pewaris')))
    g.add((URIRef(case_uri + ':pewaris'), RDF.type, K.Pewaris))
    # Assert only the caller's explicit review-track selection; never infer a
    # legal choice from a missing triple or silently approve a final share.
    policy = data.get('kebijakan_hukum')
    if policy == 'SUNNI_JUMHUR_RADD':
        g.add((case, K.kebijakanRadd, Literal(policy, datatype=XSD.string)))
    if policy in ('KHI_PASAL185_REVIEW', 'SUNNI_KLASIK_REVIEW'):
        predicate = K.kebijakanPasal185Dipilih if policy == 'KHI_PASAL185_REVIEW' else K.kebijakanKlasikDipilih
        g.add((case, predicate, Literal(True, datatype=XSD.boolean)))
    for key, value in data.get('fakta_kasus', {}).items():
        if key in CASE_COUNTS:
            # Legacy individual SWRL uses xsd:integer while aggregate WR01-17
            # uses xsd:nonNegativeInteger. Both literals express the same
            # asserted count and let one UUID case traverse both KB layers.
            g.add((case, K[key], Literal(value, datatype=XSD.integer)))
            g.add((case, K[key], Literal(value, datatype=XSD.nonNegativeInteger)))
        else:
            g.add((case, K[key], Literal(value, datatype=XSD.boolean)))
    if 'ayahHidup' in values:
        g.add((case, K.jumlahAyah, Literal(int(values['ayahHidup']), datatype=XSD.nonNegativeInteger)))
    if 'ibuHidup' in values:
        g.add((case, K.jumlahIbu, Literal(int(values['ibuHidup']), datatype=XSD.nonNegativeInteger)))
    sibling_fields = ('jumlahSaudaraKandungLakiLaki', 'jumlahSaudaraKandungPerempuan',
                      'jumlahSaudaraSeayahLakiLaki', 'jumlahSaudaraSeayahPerempuan',
                      'jumlahSaudaraSeibuTotal')
    if all(key in values for key in sibling_fields):
        full = values['jumlahSaudaraKandungLakiLaki'] + values['jumlahSaudaraKandungPerempuan']
        relevant = full + values['jumlahSaudaraSeayahLakiLaki'] + values['jumlahSaudaraSeayahPerempuan'] + values['jumlahSaudaraSeibuTotal']
        for predicate, count in ((K.jumlahSaudaraKandung, full), (K.jumlahSaudaraRelevanIbu, relevant)):
            g.add((case, predicate, Literal(count, datatype=XSD.integer)))
            g.add((case, predicate, Literal(count, datatype=XSD.nonNegativeInteger)))
    for person in data['ahli_waris']:
        node = URIRef(case_uri + ':kerabat:' + person['id'])
        if (person['hidup_saat_pewaris_wafat'] and person['hubungan_keluarga_terverifikasi']
                and not person['penghalang_waris']):
            g.add((case, K.memilikiKerabatKandidat, node))
        g.add((node, RDF.type, K[RELATION_CLASSES[person['hubungan']][0]]))
        g.add((node, K.peranKeluarga, Literal(person['hubungan'], datatype=XSD.string)))
        g.add((node, K.jenisKelaminKerabat, Literal(person['jenis_kelamin'], datatype=XSD.string)))
        g.add((node, K.hidupSaatPewarisWafat, Literal(person['hidup_saat_pewaris_wafat'], datatype=XSD.boolean)))
        g.add((node, K.hubunganKeluargaTerverifikasi, Literal(person['hubungan_keluarga_terverifikasi'], datatype=XSD.boolean)))
        if 'generasi' in person:
            g.add((node, K.generasiKeturunan, Literal(person['generasi'], datatype=XSD.integer)))
        if 'melalui_anak_id' in person:
            g.add((node, K.melaluiAnakTercatat, URIRef(case_uri + ':kerabat:' + person['melalui_anak_id'])))
    # This is a factual roster/count reconciliation marker, not an entitlement.
    # It is asserted only when every active candidate belongs to an explicitly
    # counted relation and the extended sibling-finalization prerequisites exist.
    counted_relations = {
        'istri', 'suami', 'ayah', 'ibu', 'anak_laki_laki', 'anak_perempuan',
        'cucu_laki_laki_garis_putra', 'cucu_perempuan_garis_putra',
        'saudara_kandung_laki_laki', 'saudara_kandung_perempuan',
        'saudara_seayah_laki_laki', 'saudara_seayah_perempuan',
        'saudara_seibu_laki_laki', 'saudara_seibu_perempuan',
        'kakek_dari_ayah', 'nenek_dari_ayah', 'nenek_dari_ibu',
    }
    active = [p for p in data['ahli_waris'] if p['hidup_saat_pewaris_wafat'] and
              p['hubungan_keluarga_terverifikasi'] and not p['penghalang_waris']]
    if (values.get('faktaSilsilahLengkap') is True and
            set(CORE_REQUIRED + ('jumlahNenekPenerimaLayak', 'kondisiNenekSudahDiverifikasi')) <= set(values) and
            all(p['hubungan'] in counted_relations for p in active)):
        g.add((case, K.rosterKandidatSinkron, Literal(True, datatype=XSD.boolean)))
    return g


def adjudicate_kb_decisions(case_decisions, relative_decisions, expected_count,
                            people=None, case_uri=None):
    """Apply arithmetic to KB-authored decisions without choosing heirs in Python."""
    active = people or []
    prefix = case_uri + ':kerabat:' if case_uri else None
    by_uri = {prefix + p['id']: p for p in active} if prefix else {}
    groups, weighted, singles, blocked = {}, [], [], {}
    covered_ids, blocked_ids = set(), set()
    member_groups = {}

    def members_for(decision):
        if 'relative' in decision:
            member = by_uri.get(decision['relative'])
            if not member:
                raise WarisanError('INFERENCE_CONFLICT', 'Keputusan relatif menunjuk ID di luar kasus.')
            if decision.get('roles') and member['hubungan'] not in decision['roles']:
                raise WarisanError('INFERENCE_CONFLICT', 'Peran keputusan relatif tidak cocok dengan roster.')
            return [member]
        if people is None:
            return []
        members = [p for p in active if p['hubungan'] == decision.get('role')]
        if len(members) != decision.get('count'):
            raise WarisanError('INFERENCE_CONFLICT', 'Jumlah penerima keputusan kasus tidak cocok dengan roster.')
        return members

    def merge_group(decision, share=None):
        group_id = decision['group']
        members = members_for(decision)
        count = len(members) if people is not None else decision['count']
        existing = groups.get(group_id)
        if existing is None:
            existing = groups[group_id] = {
                'group_id': group_id, 'ahli_waris': decision.get('label') or group_id,
                'jumlah': 0, 'bagian': share, 'bagian_awal': share,
                'aturan_set': set(), 'members': [], 'sources': set(),
            }
        elif share is not None and existing['bagian'] is not None and existing['bagian'] != share:
            raise WarisanError('INFERENCE_CONFLICT', f'Bagian kelompok {group_id} bertentangan.')
        new_members = [m for m in members if m['id'] not in {x['id'] for x in existing['members']}]
        if people is not None:
            for member in new_members:
                previous = member_groups.get(member['id'])
                if previous and previous != group_id:
                    raise WarisanError('INFERENCE_CONFLICT', 'Satu ID menerima dua keputusan final yang bertentangan.')
                member_groups[member['id']] = group_id
            existing['members'].extend(new_members)
            existing['jumlah'] = len(existing['members'])
            covered_ids.update(m['id'] for m in new_members)
        elif existing['jumlah'] not in (0, count):
            raise WarisanError('INFERENCE_CONFLICT', f'Jumlah kelompok {group_id} bertentangan.')
        else:
            existing['jumlah'] = count
        existing['aturan_set'].add(decision['code'])
        existing['sources'].update(decision['sources'])
        if existing['bagian'] is None and share is not None:
            existing['bagian'] = existing['bagian_awal'] = share
        return existing

    entitlement_kinds = {'FIXED', 'REMAINDER_FRACTION', 'RESIDUE_WEIGHTED', 'RESIDUE_SINGLE'}
    all_decisions = case_decisions + relative_decisions
    for decision in all_decisions:
        if decision['kind'] == 'FIXED':
            merge_group(decision, decision['fraction'])
        elif decision['kind'] == 'REMAINDER_FRACTION':
            # Deferred until all ordinary fixed shares are known.
            pass
        elif decision['kind'] == 'RESIDUE_WEIGHTED':
            weighted.append(decision)
            merge_group(decision, None)
        elif decision['kind'] == 'RESIDUE_SINGLE':
            singles.append(decision)
            merge_group(decision, None)
        elif decision['kind'] == 'BLOCKED':
            # A case-level aggregate without a recipient role cannot establish
            # which particular relative is blocked. Keep it for aggregate
            # consultations, but never use it as individual-level proof.
            if people is not None and 'relative' not in decision and not decision.get('role'):
                continue
            members = members_for(decision)
            if people is not None:
                if 'relative' in decision and not decision.get('roles'):
                    raise WarisanError('INSUFFICIENT_KNOWLEDGE', 'Keputusan hijab individual tidak menyebut peran kerabat.')
                if decision['group'] in groups:
                    raise WarisanError('INFERENCE_CONFLICT', 'Kelompok penerima juga diputus terhalang.')
            group = blocked.setdefault(decision['group'], {
                'ahli_waris': decision.get('label') or decision['group'],
                'jumlah': 0 if people is not None else decision['count'],
                'nominal': 0, 'aturan_set': set(), 'ids': [],
            })
            if people is None and group['jumlah'] != decision['count']:
                raise WarisanError('INFERENCE_CONFLICT', 'Jumlah kelompok terhalang bertentangan.')
            if people is not None:
                for member in members:
                    if member['id'] in blocked_ids and member['id'] not in group['ids']:
                        raise WarisanError('INFERENCE_CONFLICT', 'Satu ID terhalang oleh keputusan kelompok yang bertentangan.')
                    if member['id'] not in group['ids']:
                        group['ids'].append(member['id'])
                        blocked_ids.add(member['id'])
                group['jumlah'] = len(group['ids'])
            group['aturan_set'].add(decision['code'])

    ordinary_total = sum((g['bagian'] for g in groups.values() if g['bagian'] is not None), Fraction())
    remainder_fractions = [d for d in all_decisions if d['kind'] == 'REMAINDER_FRACTION']
    if len(remainder_fractions) > 1:
        raise WarisanError('INFERENCE_CONFLICT', 'Lebih dari satu keputusan pecahan-sisa final.')
    for decision in remainder_fractions:
        merge_group(decision, (1 - ordinary_total) * decision['fraction'])

    # Every recorded active relative needs an entitlement or a proven final
    # BLOCKED decision. A classification marker alone does not cover an ID.
    if people is not None:
        if covered_ids & blocked_ids:
            raise WarisanError('INFERENCE_CONFLICT', 'Satu ID menerima hak dan keputusan terhalang sekaligus.')
        missing_ids = {p['id'] for p in active} - covered_ids - blocked_ids
        if missing_ids:
            raise WarisanError('NEEDS_EXPERT_REVIEW',
                               'KB belum memberi keputusan hak atau hijab final bagi ID: ' +
                               ', '.join(sorted(missing_ids)) + '.')
    else:
        covered_groups = {d['group']: d['count'] for d in case_decisions
                          if d['kind'] in entitlement_kinds | {'BLOCKED'}}
        if sum(covered_groups.values()) != expected_count:
            raise WarisanError('NEEDS_EXPERT_REVIEW', 'KB belum mencakup seluruh jumlah kerabat yang dilaporkan.')

    shares = [g for g in groups.values() if g['bagian'] is not None]
    initial = sum((g['bagian'] for g in shares), Fraction())
    aul = [d for d in case_decisions if d['kind'] == 'AUL']
    radd = [d for d in case_decisions if d['kind'] == 'RADD']
    radd_groups = {d['group'] for d in case_decisions if d['kind'] == 'RADD_RECIPIENT'}
    excluded_groups = {d['group'] for d in case_decisions if d['kind'] == 'RADD_EXCLUDED'}
    if radd_groups & excluded_groups or (excluded_groups and not radd):
        raise WarisanError('INFERENCE_CONFLICT', 'Keputusan pool radd dan pengecualian bertentangan.')
    if initial > 1:
        if any(d['kind'] in entitlement_kinds for d in relative_decisions):
            raise WarisanError('INFERENCE_CONFLICT', 'Aul tidak dideklarasikan untuk keputusan final per-individu ini.')
        if len(aul) != 1 or radd or weighted or singles or excluded_groups:
            raise WarisanError('NEEDS_EXPERT_REVIEW', 'Keputusan final aul tidak lengkap atau bertentangan.')
        for share, adjusted in zip(shares, adjust_aul([g['bagian'] for g in shares])):
            share['bagian'] = adjusted
        method = 'aul'
    elif initial < 1:
        if (weighted or singles) and radd:
            raise WarisanError('INFERENCE_CONFLICT', 'Keputusan residu ashabah dan radd bertentangan.')
        if weighted and singles:
            raise WarisanError('INFERENCE_CONFLICT', 'Dua mekanisme residu final bertentangan.')
        residue = 1 - initial
        if weighted:
            pools = {d.get('pool') for d in weighted}
            if len(pools) != 1 or None in pools:
                raise WarisanError('INFERENCE_CONFLICT', 'Prioritas kelompok residu tidak tunggal.')
            units = sum(d['weight'] * (1 if 'relative' in d else d['count']) for d in weighted)
            if units <= 0:
                raise WarisanError('INFERENCE_CONFLICT', 'Bobot residu tidak valid.')
            for decision in weighted:
                count = 1 if 'relative' in decision else decision['count']
                group = groups[decision['group']]
                addition = residue * Fraction(decision['weight'] * count, units)
                group['bagian'] = (group['bagian'] or Fraction()) + addition
                group['bagian_awal'] = group.get('bagian_awal') or Fraction()
            method = 'furudh_ashabah' if initial else 'ashabah'
        elif singles:
            if len(singles) != 1:
                raise WarisanError('INFERENCE_CONFLICT', 'Penerima residu tunggal tidak tunggal.')
            group = groups[singles[0]['group']]
            group['bagian'] = (group['bagian'] or Fraction()) + residue
            group['bagian_awal'] = group.get('bagian_awal') or Fraction()
            method = 'furudh_ashabah' if initial else 'ashabah'
        elif radd:
            if len(radd) != 1 or not radd_groups or radd_groups | excluded_groups != set(groups):
                raise WarisanError('INSUFFICIENT_KNOWLEDGE', 'Penerima radd final dari KB tidak lengkap.')
            if any(groups[group]['bagian'] is None for group in radd_groups | excluded_groups):
                raise WarisanError('INFERENCE_CONFLICT', 'Radd memerlukan bagian tetap pada semua kelompok.')
            if any(d['kind'] == 'RADD_EXCLUDED' and
                   groups[d['group']]['jumlah'] != d['count'] for d in case_decisions):
                raise WarisanError('INFERENCE_CONFLICT', 'Jumlah anggota yang dikecualikan dari radd tidak cocok.')
            base = sum((groups[group]['bagian'] for group in radd_groups), Fraction())
            if base <= 0:
                raise WarisanError('INFERENCE_CONFLICT', 'Basis radd tidak valid.')
            for group in radd_groups:
                groups[group]['bagian'] += residue * groups[group]['bagian'] / base
            method = 'radd'
        else:
            raise WarisanError('NEEDS_EXPERT_REVIEW', 'KB belum menetapkan penerima sisa atau kebijakan radd final.')
    else:
        if weighted or singles or aul or radd or excluded_groups:
            raise WarisanError('INFERENCE_CONFLICT', 'Keputusan penyesuaian ada ketika bagian sudah habis.')
        method = 'furudh'

    final_shares = []
    for group in groups.values():
        if group['bagian'] is None:
            continue
        group['aturan'] = '+'.join(sorted(group.pop('aturan_set')))
        group.pop('sources', None)
        final_shares.append(group)
    blocked_output = []
    for group in blocked.values():
        rules = sorted(group.pop('aturan_set'))
        group['aturan'] = rules[0]
        group['aturan_penghalang'] = rules
        group['alasan'] = 'Terhalang berdasarkan keputusan final KB: ' + ', '.join(rules) + '.'
        blocked_output.append(group)
    codes = sorted({d['code'] for d in all_decisions})
    return final_shares, method, blocked_output, codes


def resolve_final_individual_decisions(data, service, case_uri, case_rows, facts):
    """Resolve any standardized case/per-relative decisions returned by Jena."""
    values = data.get('fakta_kasus', {})
    if (data.get('kebijakan_hukum', 'KHI_REVIEW') not in ('KHI_REVIEW', 'SUNNI_JUMHUR_RADD') or
            data['ada_ahli_waris_lain'] or data['ada_sengketa_atau_kondisi_khusus'] or
            values.get('faktaSilsilahLengkap') is not True or not set(CORE_REQUIRED) <= set(values)):
        return None
    people = data['ahli_waris']
    if any(not p['hidup_saat_pewaris_wafat'] or not p['hubungan_keluarga_terverifikasi'] or
           p['penghalang_waris'] for p in people):
        # The only supported deceased roster node is the verified intermediary
        # required by the KB's closed, sole-grandchild replacement rule. Keep
        # that parent in the factual roster, but never allocate a share to them.
        markers = {r.get('class') for r in case_rows}
        grandchild_cases = {KBR + 'KasusCucuLakiLakiPenggantiTunggalKHI',
                            KBR + 'KasusCucuPerempuanPenggantiTunggalKHI'}
        active = [p for p in people if p['hidup_saat_pewaris_wafat'] and
                  p['hubungan_keluarga_terverifikasi'] and not p['penghalang_waris']]
        if (not markers & grandchild_cases or len(people) != 2 or len(active) != 1 or
                active[0]['hubungan'] not in ('cucu_laki_laki_garis_putra',
                                              'cucu_perempuan_garis_putra')):
            return None
        parent = next((p for p in people if p['id'] == active[0].get('melalui_anak_id')), None)
        if (not parent or parent['hubungan'] != 'anak_laki_laki' or
                parent['hidup_saat_pewaris_wafat'] or not parent['hubungan_keluarga_terverifikasi'] or
                parent['penghalang_waris']):
            return None
        people = active
    verify_snapshot(service, case_uri, facts)
    inferred = {r.get('class') for r in case_rows}
    policy = data.get('kebijakan_hukum', 'KHI_REVIEW')
    relative_rows = service.get_relative_decisions(case_uri)
    stage1_case = parse_kb_decisions(case_rows, inferred, policy=policy)
    stage1_relative = parse_kb_decisions(relative_rows, inferred, relative=True, policy=policy)

    # Compute only the KB-declared initial fractions, then let Jena infer aul/radd.
    initial_case = [d for d in stage1_case if d['kind'] in {'FIXED', 'REMAINDER_FRACTION'}]
    initial_relative = [d for d in stage1_relative if d['kind'] == 'FIXED']
    try:
        initial_groups, _, _, _ = adjudicate_kb_decisions(
            initial_case, initial_relative, len(people), people, case_uri)
        initial_total = sum((g['bagian'] for g in initial_groups), Fraction())
    except WarisanError as exc:
        # Missing residue is expected before stage two; reconstruct the initial
        # total directly from standardized fraction decisions only.
        if exc.status not in {'NEEDS_EXPERT_REVIEW'}:
            raise
        ordinary = sum((d['fraction'] for d in initial_case + initial_relative
                        if d['kind'] == 'FIXED'), Fraction())
        remainder = [d for d in initial_case if d['kind'] == 'REMAINDER_FRACTION']
        initial_total = ordinary + ((1 - ordinary) * remainder[0]['fraction'] if len(remainder) == 1 else 0)

    case = URIRef(case_uri)
    second = Graph()
    second.add((case, K.bagianTetapSelesai, Literal(True, datatype=XSD.boolean)))
    second.add((case, K.pembilangBagianTetap, Literal(initial_total.numerator, datatype=XSD.nonNegativeInteger)))
    second.add((case, K.penyebutBagianTetap, Literal(initial_total.denominator, datatype=XSD.nonNegativeInteger)))
    service.insert_facts(second)
    stage2_rows = service.get_inferences(case_uri)
    verify_snapshot(service, case_uri, facts + second)
    stage2_classes = {r.get('class') for r in stage2_rows}
    if inferred - stage2_classes:
        raise WarisanError('INFERENCE_CONFLICT', 'Inferensi tahap awal hilang setelah fakta aritmetis ditambahkan.')
    case_decisions = parse_kb_decisions(stage2_rows, stage2_classes, policy=policy)
    relative_decisions = parse_kb_decisions(service.get_relative_decisions(case_uri), stage2_classes, relative=True, policy=policy)
    if policy == 'SUNNI_JUMHUR_RADD' and not any(
            d['kind'] == 'RADD' for d in case_decisions):
        raise WarisanError('NEEDS_EXPERT_REVIEW', 'KB belum membuktikan radd final pada profil yang dipilih.')
    if not case_decisions and not relative_decisions:
        return None
    shares, method, blocked, codes = adjudicate_kb_decisions(
        case_decisions, relative_decisions, len(people), people, case_uri)
    estate = calculate_net_estate(data)
    if not estate['harta_bersih']:
        return {'status': 'NO_DISTRIBUTABLE_ESTATE', **estate}
    grouped = calculate_nominal_distribution(estate['harta_bersih'], shares)
    individual = []
    for group, allocation in zip(shares, grouped):
        if len(group['members']) != len(allocation['nominal_individual']):
            raise WarisanError('INFERENCE_CONFLICT', 'Jumlah nominal individual tidak cocok dengan keputusan KB.')
        for member, nominal in zip(group['members'], allocation['nominal_individual']):
            individual.append({'id': member['id'], 'hubungan': member['hubungan'],
                               'bagian': allocation['bagian_per_orang'], 'nominal': nominal,
                               'aturan': group['aturan']})
    if sum(x['nominal'] for x in individual) != estate['harta_bersih']:
        raise WarisanError('INFERENCE_CONFLICT', 'Rekonsiliasi nominal individual gagal.')
    seen_meta, metadata = set(), []
    for row in stage2_rows:
        code, kode_ayat = row.get('code', ''), row.get('kodeAyat')
        if code.startswith('WR') and kode_ayat and (code, kode_ayat) not in seen_meta:
            seen_meta.add((code, kode_ayat))
            metadata.append(row)
    trace = [
        'Input individual dan kelengkapan fakta terverifikasi.',
        f"Harta bersih: {estate['harta_bersih']} rupiah.",
        'Keputusan final KB: ' + ', '.join(codes),
        f'Bagian tetap awal: {initial_total}; metode: {method}.',
        'Pembulatan largest remainder dan rekonsiliasi per-ID terverifikasi.',
    ]
    return {'status': 'SUCCESS', 'reasons': [], 'metode_pembagian': method,
            'pembagian': grouped, 'pembagian_individual': individual,
            'ahli_waris_terhalang': blocked, 'total_distribusi': estate['harta_bersih'],
            'valid': True, 'aturan_aktif': codes, 'inferensi': metadata, 'trace': trace,
            'decisions': serialize_kb_decisions(case_decisions + relative_decisions, case_uri)}


def calculate_individual_inheritance(data, service):
    """Classify relatives and return nominal only for complete final KB decisions."""
    case_uri = 'urn:hikmah:case:' + uuid.uuid4().hex
    inserted = False
    result = None
    try:
        facts = build_individual_facts(data, case_uri)
        estate = calculate_net_estate(data)
        if not service.check_connection():
            raise JenaConnectionError('Fuseki tidak terhubung.')
        inserted = True  # includes a timed-out INSERT that may have succeeded
        service.insert_facts(facts)
        rows = service.get_relative_inferences(case_uri)
        case_rows = service.get_inferences(case_uri)
        by_id = {p['id']: set() for p in data['ahli_waris']}
        for row in rows:
            prefix = case_uri + ':kerabat:'
            if row.get('relative', '').startswith(prefix) and row.get('class', '').startswith(KBR):
                identifier = row['relative'][len(prefix):]
                if identifier in by_id:
                    by_id[identifier].add(row['class'][len(KBR):])
        for identifier, types in by_id.items():
            portions = [name for name in types if name.startswith('Bagian')]
            if len(portions) > 1 or (portions and any(name.startswith('TerhalangOleh') for name in types)):
                raise WarisanError('INFERENCE_CONFLICT', f'Klasifikasi bagian/hijab {identifier} bertentangan.')
        candidates = [{'id': p['id'], 'hubungan': p['hubungan'],
                       'status_data': ('PENGHALANG_DILAPORKAN' if p['penghalang_waris'] else
                                        'WAFAT_SEBELUM_PEWARIS' if not p['hidup_saat_pewaris_wafat'] else
                                        'HUBUNGAN_BELUM_TERVERIFIKASI' if not p['hubungan_keluarga_terverifikasi'] else
                                        'TERHALANG' if any(n.startswith('TerhalangOleh') for n in by_id[p['id']]) else 'KANDIDAT'),
                       'kelas_inferensi': sorted(by_id[p['id']])}
                      for p in data['ahli_waris']]
        status = ('OUT_OF_SCOPE' if data['ada_ahli_waris_lain'] else
                  'NEEDS_EXPERT_REVIEW' if data['ada_sengketa_atau_kondisi_khusus'] or
                  any(p['hubungan'] == 'ahli_waris_pengganti_khi' for p in data['ahli_waris']) else
                  'INCOMPLETE_DATA' if data.get('fakta_kasus', {}).get('faktaSilsilahLengkap') is not True else
                  'INCOMPLETE_DATA' if all(p['hubungan'] in {'istri','suami','ayah','ibu','anak_laki_laki','anak_perempuan'}
                                           for p in data['ahli_waris']) and not set(CORE_REQUIRED) <= set(data.get('fakta_kasus', {})) else
                  'TERHALANG' if all(p['status_data'] == 'TERHALANG' for p in candidates) else
                  'NEEDS_EXPERT_REVIEW')
        review_reason = ('Terdapat ahli waris lain di luar daftar hubungan yang didukung sistem (ada_ahli_waris_lain = Ya).'
                         if status == 'OUT_OF_SCOPE' else
                         'Profil pemeriksaan ahli yang dipilih belum memiliki keputusan pembagian final; klasifikasi kerabat bukan nominal.'
                         if data.get('kebijakan_hukum') in ('KHI_PASAL185_REVIEW', 'SUNNI_KLASIK_REVIEW') else
                         'KB belum membuktikan keputusan final untuk semua kerabat dan seluruh sisa harta. Lihat klasifikasi per ID; nominal belum tersedia.')
        result = {'status': status, **estate,
                   'reasons': [review_reason],
                  'kebijakan_hukum': data.get('kebijakan_hukum', 'KHI_REVIEW'),
                  'kandidat': candidates,
                  'penanda_kasus': sorted({r['class'][len(KBR):] for r in case_rows if r.get('class', '').startswith(KBR)}),
                   'case_uri': case_uri}
        if status == 'NEEDS_EXPERT_REVIEW':
            verified = resolve_final_individual_decisions(data, service, case_uri, case_rows, facts)
            if verified:
                if verified['status'] == 'SUCCESS':
                    result.update(verified)
                    result['reasons'] = []
                    awarded = {p['id'] for p in verified['pembagian_individual']}
                    for person in candidates:
                        if person['id'] in awarded:
                            person['status_data'] = 'FINAL'
                else:
                    reason = ('Kewajiban melebihi harta; tidak ada harta bersih yang dapat dibagikan.'
                              if verified.get('kewajiban_belum_terlunasi', 0) > 0
                              else 'Tidak ada harta bersih yang dapat dibagikan.')
                    result = {**verified, 'reasons': [reason],
                              'kebijakan_hukum': data.get('kebijakan_hukum', 'KHI_REVIEW'),
                              'kandidat': candidates, 'case_uri': case_uri}
    except JenaConnectionError as exc:
        result = {'status': 'CONNECTION_ERROR', 'reasons': [str(exc)]}
    except (WarisanError, JenaError) as exc:
        status = getattr(exc, 'status', 'REASONING_ERROR')
        if status == 'NEEDS_EXPERT_REVIEW' and result and result.get('status') == status:
            result['reasons'] = [str(exc)]
        else:
            result = {'status': status, 'reasons': [str(exc)]}
    except Exception as exc:
        result = {'status': 'REASONING_ERROR', 'reasons': [str(exc)]}
    finally:
        if inserted:
            try:
                service.delete_case(case_uri)
            except Exception as exc:
                result = {'status': 'REASONING_ERROR', 'reasons': [f'Pembersihan gagal untuk {case_uri}: {exc}']}
    return result


def build_rdf_facts(data, case_uri, extended=False):
    JenaService._validate_case(case_uri)
    validate_input(data)
    if validate_scope(data, extended=extended)['status'] != 'SUPPORTED':
        raise WarisanError('OUT_OF_SCOPE', 'Kasus tidak memenuhi cakupan.')
    g, case, f = Graph(), URIRef(case_uri), data['keluarga']
    g.add((case, RDF.type, K.KasusWarisDalamCakupan))
    g.add((case, K.faktaKeluargaLengkap, Literal(True, datatype=XSD.boolean)))
    siblings = sum(f[key] for key in ('jumlah_saudara_kandung', 'jumlah_saudara_seayah', 'jumlah_saudara_seibu'))
    g.add((case, K.jumlahSaudaraRelevanIbu, Literal(siblings, datatype=XSD.nonNegativeInteger)))
    for key, prop in [('jumlah_istri', K.jumlahIstri), ('jumlah_suami', K.jumlahSuami), ('jumlah_anak_laki_laki', K.jumlahAnakLakiLaki), ('jumlah_anak_perempuan', K.jumlahAnakPerempuan), ('jumlah_saudara_kandung', K.jumlahSaudaraKandung)]:
        g.add((case, prop, Literal(f[key], datatype=XSD.nonNegativeInteger)))
    g.add((case, K.jumlahAnak, Literal(f['jumlah_anak_laki_laki'] + f['jumlah_anak_perempuan'], datatype=XSD.nonNegativeInteger)))
    for key, prop in [('ayah_hidup', K.ayahHidup), ('ibu_hidup', K.ibuHidup)]:
        g.add((case, prop, Literal(f[key], datatype=XSD.boolean)))
    g.add((case, K.jumlahAyah, Literal(int(f['ayah_hidup']), datatype=XSD.nonNegativeInteger)))
    g.add((case, K.jumlahIbu, Literal(int(f['ibu_hidup']), datatype=XSD.nonNegativeInteger)))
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
    """Compatibility wrapper over the standardized KB-decision contract."""
    classes = {row.get('class') for row in inferences}
    decisions = parse_kb_decisions(inferences, classes)
    if not decisions:
        raise WarisanError('INSUFFICIENT_KNOWLEDGE' if not inferences else 'INFERENCE_CONFLICT',
                           'Tidak ada keputusan final terstandar dari KB.')
    shares, _, _, _ = adjudicate_kb_decisions(
        decisions, [], aggregate_relative_count(data), people=None)
    return shares


def calculate_fixed_shares(shares):
    return sum((s['bagian'] for s in shares), Fraction())


def adjust_aul(shares):
    total = sum(shares, Fraction())
    if total <= 1:
        raise ValueError('Aul memerlukan total pecahan melebihi satu.')
    return [share / total for share in shares]


def aggregate_relative_count(data):
    """Count asserted relatives; this is roster arithmetic, not entitlement logic."""
    family = data['keluarga']
    return (family['jumlah_istri'] + family['jumlah_suami'] +
            family['jumlah_anak_laki_laki'] + family['jumlah_anak_perempuan'] +
            int(family['ayah_hidup']) + int(family['ibu_hidup']) +
            family['jumlah_saudara_kandung'] + family['jumlah_saudara_seayah'] +
            family['jumlah_saudara_seibu'])


def distribute_residue(shares, inferences, data):
    """Legacy arithmetic adapter; weights must be present and unique in KB rows."""
    fixed = calculate_fixed_shares(shares)
    if fixed >= 1:
        raise WarisanError('INFERENCE_CONFLICT', 'Tidak ada residu positif untuk dibagikan.')
    rows = [row for row in inferences if row.get('code') and row.get('kodeAyat') and
            row.get('bobotPutra') is not None and row.get('bobotPutri') is not None]
    try:
        weights = {(int(row['bobotPutra']), int(row['bobotPutri'])) for row in rows}
    except (ValueError, TypeError) as exc:
        raise WarisanError('INSUFFICIENT_KNOWLEDGE', 'Bobot residu KB tidak valid.') from exc
    if len(weights) != 1 or min(next(iter(weights))) <= 0:
        raise WarisanError('INFERENCE_CONFLICT' if weights else 'INSUFFICIENT_KNOWLEDGE',
                           'Bobot residu KB hilang atau bertentangan.')
    male_weight, female_weight = weights.pop()
    family = data['keluarga']
    male_count = family['jumlah_anak_laki_laki']
    female_count = family['jumlah_anak_perempuan']
    units = male_weight * male_count + female_weight * female_count
    if units <= 0:
        raise WarisanError('INFERENCE_CONFLICT', 'Jumlah unit residu tidak positif.')
    residue = 1 - fixed
    code = rows[0]['code']
    if male_count:
        shares.append({'ahli_waris': 'Anak laki-laki', 'jumlah': male_count,
                       'bagian': residue * Fraction(male_weight * male_count, units),
                       'bagian_awal': Fraction(), 'aturan': code})
    if female_count:
        shares.append({'ahli_waris': 'Anak perempuan', 'jumlah': female_count,
                       'bagian': residue * Fraction(female_weight * female_count, units),
                       'bagian_awal': Fraction(), 'aturan': code})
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
    # SPARQL 1.1 treats plain literals and explicit xsd:string as equivalent.
    def datatype(value):
        return None if value in (None, str(XSD.string)) else value
    actual = {(r['p']['value'], r['o']['value'], datatype(r['o'].get('datatype'))) for r in rows}
    expected = {(str(p), str(o), datatype(str(o.datatype) if o.datatype else None))
                for s, p, o in facts if s == subject and p in predicates}
    if actual != expected:
        raise WarisanError('INFERENCE_CONFLICT', 'Fakta kasus berubah selama reasoning; snapshot tidak valid.')


def verify_decision_projection(service, rows):
    """Detect a client/proxy that strips metadata from an inferred FINAL class."""
    classes = sorted({row.get('class') for row in rows
                      if row.get('class', '').startswith(KBR)})
    if not classes:
        return
    values = ' '.join(URIRef(cls).n3() for cls in classes)
    query = f'''PREFIX k: <{KBR}>
        SELECT DISTINCT ?class WHERE {{
          VALUES ?class {{ {values} }}
          ?class k:statusKeputusan "FINAL" .
        }}'''
    expected = {row['class']['value'] for row in
                service.execute_query(query)['results']['bindings']}
    projected = {row.get('class') for row in rows if row.get('decisionStatus') == 'FINAL'}
    if expected - projected:
        raise WarisanError('INFERENCE_CONFLICT', 'Metadata keputusan FINAL hilang dari proyeksi SPARQL.')


def resolve_extended(service, case_uri, data, facts, stage1):
    """Two-stage KB resolution: Python supplies only the computed fixed total."""
    classes = {row.get('class') for row in stage1}
    stage1_decisions = parse_kb_decisions(stage1, classes)
    if not stage1_decisions:
        raise WarisanError('INSUFFICIENT_KNOWLEDGE' if not stage1 else 'NEEDS_EXPERT_REVIEW',
                           'Jena tidak mengembalikan keputusan final terstandar.')
    verify_decision_projection(service, stage1)
    fixed_by_group = {}
    for decision in stage1_decisions:
        if decision['kind'] == 'FIXED':
            old = fixed_by_group.setdefault(decision['group'], decision['fraction'])
            if old != decision['fraction']:
                raise WarisanError('INFERENCE_CONFLICT', 'Bagian awal kelompok bertentangan.')
    fixed = sum(fixed_by_group.values(), Fraction())
    remainder_fractions = [d for d in stage1_decisions if d['kind'] == 'REMAINDER_FRACTION']
    if len(remainder_fractions) > 1:
        raise WarisanError('INFERENCE_CONFLICT', 'Pecahan atas sisa tidak tunggal.')
    if remainder_fractions:
        fixed += (1 - fixed) * remainder_fractions[0]['fraction']
    verify_snapshot(service, case_uri, facts)
    case = URIRef(case_uri)
    second = Graph()
    second.add((case, K.bagianTetapSelesai, Literal(True, datatype=XSD.boolean)))
    second.add((case, K.pembilangBagianTetap, Literal(fixed.numerator, datatype=XSD.nonNegativeInteger)))
    second.add((case, K.penyebutBagianTetap, Literal(fixed.denominator, datatype=XSD.nonNegativeInteger)))
    service.insert_facts(second)
    stage2 = service.get_inferences(case_uri)
    verify_snapshot(service, case_uri, facts + second)
    cls2 = {row.get('class') for row in stage2}
    verify_decision_projection(service, stage2)
    if classes - cls2:
        raise WarisanError('INFERENCE_CONFLICT', 'Inferensi awal berubah antara tahap satu dan tahap dua.')
    decisions = parse_kb_decisions(stage2, cls2)
    shares, method, blocked, codes = adjudicate_kb_decisions(
        decisions, [], aggregate_relative_count(data), people=None)
    return (shares, stage2, fixed, method, blocked, codes,
            serialize_kb_decisions(decisions))


def calculate_inheritance(data, jena_service=None, extended=False):
    service = jena_service or JenaService()
    if isinstance(data, dict) and 'ahli_waris' in data:
        return calculate_individual_inheritance(data, service)
    case_uri = 'urn:hikmah:case:' + uuid.uuid4().hex
    inserted = False
    result = None
    try:
        validate_input(data)
        if data.get('kebijakan_hukum', 'KHI_REVIEW') != 'KHI_REVIEW':
            raise WarisanError('NEEDS_EXPERT_REVIEW', 'Keputusan final agregat tidak divalidasi untuk kebijakan hukum ini.')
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
        shares, inferences, fixed, method, blocked, decision_codes, decisions = resolve_extended(
            service, case_uri, data, facts, inferences)
        distribution = calculate_nominal_distribution(estate['harta_bersih'], shares)
        # Preserve the legacy verse-evidence list; policy-only decisions are
        # exposed separately in ``decisions`` with their KHI/Sunnah sources.
        metadata = [x for x in inferences if x.get('code', '').startswith('WR') and x.get('kodeAyat')]
        result = {'status': 'SUCCESS', **estate, 'case_uri': case_uri, 'metode_pembagian': method,
                  'aturan_aktif': sorted({x['code'] for x in metadata}), 'inferensi': metadata,
                  'keputusan_final_kb': decision_codes, 'decisions': decisions, 'pembagian': distribution,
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
