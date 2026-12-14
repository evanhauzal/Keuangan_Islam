"""Tahap 3 safety and ontology metadata checks; no mock pretends to be Fuseki."""
import copy
from fractions import Fraction
from pathlib import Path
import unittest

from rdflib import Graph, Literal, Namespace, RDF, OWL

from engine.jena_service import KBR
from engine.jena_service import JenaService, JenaError
from engine.warisan import (WarisanError, build_individual_facts,
                            calculate_inheritance, distribute_residue, knowledge_fraction,
                            resolve_extended)
from tests.test_tahap2 import sample

K = Namespace(KBR)
SOURCE = Path(__file__).resolve().parent.parent / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'


class Tahap3Metadata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = Graph().parse(SOURCE)

    def test_legal_metadata_is_in_owl_not_python(self):
        for cls, num, den, receiver in (
            ('BagianIstriSeperdelapan', 1, 8, 'Istri'),
            ('BagianSuamiSeperempat', 1, 4, 'Suami'),
            ('BagianIbuSeperenam', 1, 6, 'Ibu'),
            ('BagianAnakPerempuanDuaPertiga', 2, 3, 'Anak perempuan'),
            ('BagianIbuSepertiga', 1, 3, 'Ibu'),
            ('IbuSepertigaSisaSuami', 1, 3, 'Ibu')):
            with self.subTest(cls=cls):
                self.assertEqual(int(self.graph.value(K[cls], K.pembilangBagianHukum)), num)
                self.assertEqual(int(self.graph.value(K[cls], K.penyebutBagianHukum)), den)
                self.assertEqual(str(self.graph.value(K[cls], K.penerimaKelompokHukum)), receiver)
        self.assertIn((K.pembilangBagianHukum, RDF.type, OWL.DatatypeProperty), self.graph)
        self.assertEqual(int(self.graph.value(K.AnakLakiLakiAshabah, K.bobotAnakLakiLaki)), 2)

    def test_missing_and_conflicting_fractions_never_fall_back(self):
        row = {'class': KBR + 'BagianIstriSeperdelapan', 'code': 'WR01', 'kodeAyat': '4:12',
               'pembilang': '1', 'penyebut': '8', 'penerima': 'Istri'}
        self.assertEqual(knowledge_fraction([row], 'BagianIstriSeperdelapan', 'WR01'), ('Istri', Fraction(1, 8)))
        for rows, status in (([], 'INSUFFICIENT_KNOWLEDGE'),
                             ([{**row, 'penyebut': '0'}], 'INFERENCE_CONFLICT'),
                             ([row, {**row, 'penyebut': '4'}], 'INFERENCE_CONFLICT'),
                             ([{**row, 'code': 'WR99'}], 'INSUFFICIENT_KNOWLEDGE')):
            with self.subTest(rows=rows), self.assertRaises(WarisanError) as caught:
                knowledge_fraction(rows, 'BagianIstriSeperdelapan', 'WR01')
            self.assertEqual(caught.exception.status, status)

    def test_ashabah_weights_must_be_from_knowledge_base(self):
        data = {'keluarga': {'jumlah_anak_laki_laki': 1, 'jumlah_anak_perempuan': 1}}
        row = {'class': KBR + 'AnakLakiLakiAshabah', 'code': 'WR07', 'kodeAyat': '4:11',
               'bobotPutra': '2', 'bobotPutri': '1'}
        shares = distribute_residue([], [row], data)
        self.assertEqual([s['bagian'] for s in shares], [Fraction(2, 3), Fraction(1, 3)])
        for rows in ([{k:v for k,v in row.items() if k != 'bobotPutra'}], [row, {**row, 'bobotPutra': '3'}]):
            with self.assertRaises(WarisanError):
                distribute_residue([], rows, data)


class Tahap3Lineage(unittest.TestCase):
    def test_cucu_requires_verified_son_and_generation(self):
        original = sample()
        original['ahli_waris'][0].update(id='c1', hubungan='cucu_perempuan_garis_putra',
                                         generasi=2, melalui_anak_id='a1')
        self.assertEqual(calculate_inheritance(original, object())['status'], 'INCOMPLETE_DATA')
        original['ahli_waris'].append(dict(original['ahli_waris'][0], id='a1',
                                          hubungan='anak_laki_laki', jenis_kelamin='laki_laki', generasi=0,
                                          hidup_saat_pewaris_wafat=False))
        result = calculate_inheritance(original, object())
        # Now validation passes; unreachable mock cannot certify any inheritance.
        self.assertNotEqual(result['status'], 'SUCCESS')
        original['ahli_waris'][1]['hubungan_keluarga_terverifikasi'] = False
        self.assertEqual(calculate_inheritance(original, object())['status'], 'INCOMPLETE_DATA')
        original['ahli_waris'][1]['hubungan_keluarga_terverifikasi'] = True
        original['ahli_waris'][0]['generasi'] = 3
        self.assertEqual(calculate_inheritance(original, object())['status'], 'NEEDS_EXPERT_REVIEW')

    def test_cucu_parent_is_not_eligible_but_lineage_is_asserted(self):
        data = sample()
        data['ahli_waris'][0].update(id='c1', hubungan='cucu_laki_laki_garis_putra',
                                     jenis_kelamin='laki_laki', generasi=2, melalui_anak_id='a1')
        data['ahli_waris'].append({'id': 'a1', 'hubungan': 'anak_laki_laki', 'jenis_kelamin': 'laki_laki',
                                  'hidup_saat_pewaris_wafat': False, 'hubungan_keluarga_terverifikasi': True,
                                  'penghalang_waris': False})
        uri = 'urn:hikmah:case:' + 'a'*32
        graph = build_individual_facts(data, uri)
        self.assertIn((K.melaluiAnakTercatat, RDF.type, OWL.ObjectProperty), Graph().parse(SOURCE))
        from rdflib import URIRef
        self.assertIn((URIRef(uri+':kerabat:c1'), K.melaluiAnakTercatat, URIRef(uri+':kerabat:a1')), graph)
        self.assertNotIn((URIRef(uri), K.memilikiKerabatKandidat, URIRef(uri+':kerabat:a1')), graph)

    def test_out_of_scope_and_missing_facts_no_nominal(self):
        for mutation, status in (('ada_ahli_waris_lain', 'OUT_OF_SCOPE'),
                                 ('faktaSilsilahLengkap', 'INCOMPLETE_DATA')):
            data = sample()
            if mutation == 'faktaSilsilahLengkap': del data['fakta_kasus'][mutation]
            else: data[mutation] = True
            class Mock:
                def check_connection(self): return True
                def insert_facts(self, graph): pass
                def get_relative_inferences(self, uri): return []
                def get_inferences(self, uri): return []
                def delete_case(self, uri): pass
            result = calculate_inheritance(data, Mock())
            self.assertEqual(result['status'], status)
            self.assertNotIn('pembagian', result)

    def test_umariyatain_not_final_despite_candidate_inference(self):
        from tests.test_warisan import IntegrationLanjutan
        data = IntegrationLanjutan().case(2)
        rows = [{'class': KBR + cls, 'code': code, 'kodeAyat': '4:11'} for cls, code in (
            ('BagianSuamiSetengah', 'WR04'), ('IbuSepertigaSisaSuami', 'WR16'),
            ('AyahPenerimaSisa', 'WR12'))]
        with self.assertRaises(WarisanError) as caught:
            resolve_extended(object(), 'urn:hikmah:case:'+'a'*32, data, Graph(), rows)
        self.assertEqual(caught.exception.status, 'NEEDS_EXPERT_REVIEW')

    def test_api_and_csp_never_show_nominal_for_candidate(self):
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from backend.main import app
        with TestClient(app) as client, patch('backend.main.calculate_inheritance', return_value={
                'status': 'NEEDS_EXPERT_REVIEW', 'kandidat': [{'id': 'n1'}]}):
            self.assertNotIn('pembagian', client.post('/api/warisan', json=sample()).json())
            result = client.post('/api/csp/distribusi-aset', json={'warisan': sample(),
                                   'residual': {'kewajiban_selesai': True, 'aset': []}}).json()
            self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW')
            self.assertNotIn('alokasi', result)
            self.assertEqual(client.get('/warisan.html').status_code, 200)
            self.assertEqual(client.get('/static/warisan-individual.js').status_code, 200)
        forged = sample()
        forged['pembagian_individual'] = [{'id': 'n1', 'nominal': 120}]
        with TestClient(app) as client:
            self.assertEqual(client.post('/api/warisan', json=forged).json()['status'], 'INVALID_INPUT')


class LiveTahap3(unittest.TestCase):
    """Real Fuseki only; requires restarted compose with updated OWL mount."""
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        try:
            if not cls.service.check_connection():
                raise unittest.SkipTest('Fuseki tidak aktif')
            if not cls.service.execute_query(f'ASK {{ <{KBR}BagianIstriSeperdelapan> <{KBR}penyebutBagianHukum> 8 }}')['boolean']:
                raise unittest.SkipTest('OWL Tahap 3 belum dimuat; restart Fuseki')
        except JenaError as exc:
            raise unittest.SkipTest(f'Fuseki tidak tersedia: {exc}')

    def test_spouse_son_nominal_metadata_and_cleanup(self):
        from tests.test_warisan import fixture
        d = fixture()
        d['keluarga'].update(jumlah_saudara_kandung=0, jumlah_anak_perempuan=0,
                            jumlah_anak_laki_laki=1)
        d['aset'][0]['nilai_rupiah'] = 140
        d['utang'] = []
        d['biaya_jenazah'] = 0
        result = calculate_inheritance(d, self.service, extended=True)
        self.assertEqual(result['status'], 'SUCCESS', result)
        self.assertEqual({x['ahli_waris']: x['nominal_total'] for x in result['pembagian']},
                         {'Istri': 17, 'Anak laki-laki': 123})  # 140/8 rounded largest remainder
        self.assertFalse(self.service.execute_query(f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])
        self.assertFalse(self.service.execute_query(
            f'ASK {{ <{result["case_uri"]}> <{KBR}memilikiKerabatKandidat> ?p }}')['boolean'])

    def test_sparql_positive_negative_metadata_and_case_isolation(self):
        import uuid
        from tests.test_warisan import fixture
        from engine.warisan import build_rdf_facts
        first, second = ['urn:hikmah:case:' + uuid.uuid4().hex for _ in range(2)]
        a, b = fixture(), fixture()
        a['keluarga'].update(jumlah_saudara_kandung=0)
        b['keluarga'].update(jumlah_saudara_kandung=0, jumlah_istri=0)
        try:
            self.service.insert_facts(build_rdf_facts(a, first))
            self.service.insert_facts(build_rdf_facts(b, second))
            rows_a = self.service.get_inferences(first)
            rows_b = self.service.get_inferences(second)
            self.assertEqual(knowledge_fraction(rows_a, 'BagianIstriSeperdelapan', 'WR01'),
                             ('Istri', Fraction(1, 8)))
            self.assertFalse(any(x['class'] == KBR+'BagianIstriSeperdelapan' for x in rows_b))
        finally:
            self.service.delete_case(first)
            self.service.delete_case(second)

    def test_individual_nominal_only_for_complete_family(self):
        data = sample()
        data['ahli_waris'] = [
            {'id': 'w1', 'hubungan': 'istri', 'jenis_kelamin': 'perempuan',
             'hidup_saat_pewaris_wafat': True, 'hubungan_keluarga_terverifikasi': True, 'penghalang_waris': False},
            {'id': 's1', 'hubungan': 'anak_laki_laki', 'jenis_kelamin': 'laki_laki',
             'hidup_saat_pewaris_wafat': True, 'hubungan_keluarga_terverifikasi': True, 'penghalang_waris': False}]
        data['fakta_kasus'] = {**dict.fromkeys(('jumlahCucuLakiLakiGarisPutra',
            'jumlahCucuPerempuanGarisPutra', 'jumlahSaudaraKandungLakiLaki',
            'jumlahSaudaraKandungPerempuan', 'jumlahSaudaraSeayahLakiLaki',
            'jumlahSaudaraSeayahPerempuan', 'jumlahSaudaraSeibuTotal', 'jumlahAnakPerempuan',
            'jumlahSuami'), 0), 'faktaSilsilahLengkap': True,
            'jumlahAnak': 1, 'jumlahAnakLakiLaki': 1, 'jumlahIstri': 1,
            'ayahHidup': False, 'ibuHidup': False, 'kakekDariAyahHidup': False,
            'adaHartaBersama': False, 'adaWasiatTerverifikasi': False}
        result = calculate_inheritance(data, self.service)
        self.assertEqual(result['status'], 'SUCCESS', result)
        self.assertEqual({x['id']: x['nominal'] for x in result['pembagian_individual']},
                         {'w1': 15, 's1': 105})
        self.assertFalse(self.service.execute_query(f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])
        from fastapi.testclient import TestClient
        from backend.main import app
        with TestClient(app) as client:
            response = client.post('/api/warisan', json=data).json()
            self.assertEqual(response['status'], 'SUCCESS', response)
            self.assertEqual({p['id']: p['nominal'] for p in response['pembagian_individual']},
                             {'w1': 15, 's1': 105})
            allocation = client.post('/api/csp/distribusi-aset', json={
                'warisan': data, 'residual': {'kewajiban_selesai': True, 'aset': data['aset']}}).json()
            self.assertIn(allocation['status'], ('OPTIMAL', 'FEASIBLE'), allocation)
            self.assertEqual(sorted(p['total'] for p in allocation['alokasi']), [15, 105])
        missing = copy.deepcopy(data)
        del missing['fakta_kasus']['jumlahIstri']
        self.assertEqual(calculate_inheritance(missing, self.service)['status'], 'INCOMPLETE_DATA')
        conflict = copy.deepcopy(data)
        conflict['fakta_kasus']['jumlahIstri'] = 0
        self.assertEqual(calculate_inheritance(conflict, self.service)['status'], 'INFERENCE_CONFLICT')


if __name__ == '__main__':
    unittest.main()
