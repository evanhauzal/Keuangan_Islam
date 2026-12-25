"""Tahap 3D: live legal-boundary assertions and new verified individual cases.

Expected final arithmetic: KHI 176–180 (children/spouses/parents), KHI 193
for radd with no spouse. F01 individual uses the explicitly adopted 177/178/193
policy; legacy aggregate F01 and F04/F05 remain outside that approved subset.
"""
import copy
import unittest
import uuid

from engine.jena_service import JenaService, KBR
from engine.warisan import build_rdf_facts, calculate_inheritance
from tests.test_tahap3c import core_case


class Tahap3DLive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        try:
            if not cls.service.check_connection():
                raise unittest.SkipTest('Fuseki tidak terhubung')
        except Exception as exc:
            raise unittest.SkipTest('Fuseki tidak tersedia: ' + str(exc))

    def test_f01_f04_f05_evidence_without_unapproved_nominals(self):
        from tests.test_warisan import IntegrationLanjutan
        cases = ((1, {'BagianIbuSepertiga', 'AyahPenerimaSisa'}),
                 (4, {'BagianDasarAyahSeperenam', 'BagianAnakPerempuanTunggal',
                      'AyahPenerimaSisa'}),
                 (5, {'BagianIstriSeperdelapan', 'BagianAnakPerempuanTunggal',
                      'TidakAdaAshabahTercakup'}))
        for number, expected in cases:
            with self.subTest(case=number):
                data = IntegrationLanjutan().case(number)
                uri = 'urn:hikmah:case:' + uuid.uuid4().hex
                try:
                    self.service.insert_facts(build_rdf_facts(data, uri, extended=True))
                    classes = {r['class'][len(KBR):] for r in self.service.get_inferences(uri)
                               if r['class'].startswith(KBR)}
                    self.assertTrue(expected <= classes, classes)
                    self.assertNotIn('KasusUmariyatainKHI', classes)
                    if number == 5:
                        # RaddLayak is NOT a final decision when a spouse exists.
                        from rdflib import Graph, URIRef, Literal, XSD
                        from engine.warisan import K
                        graph = Graph()
                        case = URIRef(uri)
                        for p, value, dtype in ((K.bagianTetapSelesai, True, XSD.boolean),
                                                (K.pembilangBagianTetap, 5, XSD.nonNegativeInteger),
                                                (K.penyebutBagianTetap, 8, XSD.nonNegativeInteger)):
                            graph.add((case, p, Literal(value, datatype=dtype)))
                        self.service.insert_facts(graph)
                        classes = {r['class'][len(KBR):] for r in self.service.get_inferences(uri)
                                   if r['class'].startswith(KBR)}
                        self.assertIn('RaddLayak', classes)
                        self.assertNotIn('RaddKHI193TanpaPasangan', classes)
                finally:
                    self.service.delete_case(uri)
                self.assertFalse(self.service.execute_query(f'ASK {{ <{uri}> ?p ?o }}')['boolean'])
                result = calculate_inheritance(data, self.service, extended=True)
                self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)
                self.assertNotIn('pembagian', result)
                if number == 1:
                    different = IntegrationLanjutan().case(2)
                    different['kebijakan_hukum'] = 'SUNNI_KLASIK_REVIEW'
                    rejected = calculate_inheritance(different, self.service, extended=True)
                    self.assertEqual(rejected['status'], 'NEEDS_EXPERT_REVIEW', rejected)
                    self.assertNotIn('pembagian', rejected)
                missing = copy.deepcopy(data)
                missing['keluarga']['jumlah_saudara_seayah'] = None
                result = calculate_inheritance(missing, self.service, extended=True)
                self.assertEqual(result['status'], 'INCOMPLETE_DATA', result)
                self.assertNotIn('pembagian', result)

    def test_single_daughter_radd_individual(self):
        data = core_case(['anak_perempuan'], amount=120)
        result = calculate_inheritance(data, self.service)
        self.assertEqual(result['status'], 'SUCCESS', result)
        self.assertEqual(result['metode_pembagian'], 'radd')
        self.assertEqual(result['pembagian_individual'][0]['nominal'], 120)
        self.assertEqual(result['total_distribusi'], 120)
        other_policy = copy.deepcopy(data)
        other_policy['kebijakan_hukum'] = 'SUNNI_KLASIK_REVIEW'
        result = calculate_inheritance(other_policy, self.service)
        self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)
        self.assertNotIn('pembagian', result)

    def test_son_daughter_parent_spouse_2_to_1_individual(self):
        relations = ['istri', 'ibu', 'ayah', 'anak_laki_laki', 'anak_laki_laki',
                     'anak_perempuan', 'anak_perempuan']
        data = core_case(relations, amount=720)
        result = calculate_inheritance(data, self.service)
        self.assertEqual(result['status'], 'SUCCESS', result)
        self.assertEqual(result['metode_pembagian'], 'furudh_ashabah')
        self.assertEqual({r['id']: r['nominal'] for r in result['pembagian_individual']},
                         dict(zip(('p0','p1','p2','p3','p4','p5','p6'), (90,120,120,130,130,65,65))))
        self.assertEqual(result['total_distribusi'], 720)
        self.assertTrue(result['valid'])
        wrong = copy.deepcopy(data)
        wrong['fakta_kasus']['jumlahAnakPerempuan'] = 1
        self.assertEqual(calculate_inheritance(wrong, self.service)['status'], 'INFERENCE_CONFLICT')

    def test_maternal_line_grandchild_requires_explicit_review_policy(self):
        data = core_case(['anak_perempuan'])
        parent = data['ahli_waris'][0]
        parent['hidup_saat_pewaris_wafat'] = False
        data['fakta_kasus']['jumlahAnak'] = 0
        data['fakta_kasus']['jumlahAnakPerempuan'] = 0
        grandchild = dict(parent, id='gc', hubungan='cucu_perempuan_garis_putri', generasi=2,
                          melalui_anak_id=parent['id'], hidup_saat_pewaris_wafat=True)
        data['ahli_waris'].append(grandchild)
        for policy in ('KHI_PASAL185_REVIEW', 'SUNNI_KLASIK_REVIEW'):
            with self.subTest(policy=policy):
                trial = copy.deepcopy(data)
                trial['kebijakan_hukum'] = policy
                result = calculate_inheritance(trial, self.service)
                self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)
                self.assertNotIn('pembagian', result)
                candidate = next(p for p in result['kandidat'] if p['id'] == 'gc')
                self.assertIn('CucuDariAnakPerempuan', candidate['kelas_inferensi'])
                self.assertNotIn('CucuPerempuanDariAnakLakiLaki', candidate['kelas_inferensi'])
                self.assertEqual('KasusPenggantiKHI185PerluReview' in result['penanda_kasus'],
                                 policy == 'KHI_PASAL185_REVIEW')
        self.assertEqual(calculate_inheritance(data, self.service)['status'], 'NEEDS_EXPERT_REVIEW')
        wrong_line = copy.deepcopy(data)
        wrong_line['kebijakan_hukum'] = 'KHI_PASAL185_REVIEW'
        wrong_line['ahli_waris'][0]['hubungan'] = 'anak_laki_laki'
        wrong_line['ahli_waris'][0]['jenis_kelamin'] = 'laki_laki'
        self.assertEqual(calculate_inheritance(wrong_line, self.service)['status'], 'INCOMPLETE_DATA')
        wrong_line = copy.deepcopy(data)
        wrong_line['kebijakan_hukum'] = 'KHI_PASAL185_REVIEW'
        wrong_line['ahli_waris'][1]['melalui_anak_id'] = 'unknown'
        self.assertEqual(calculate_inheritance(wrong_line, self.service)['status'], 'INCOMPLETE_DATA')
        living_parent = copy.deepcopy(data)
        living_parent['kebijakan_hukum'] = 'KHI_PASAL185_REVIEW'
        living_parent['ahli_waris'][0]['hidup_saat_pewaris_wafat'] = True
        living_parent['fakta_kasus']['jumlahAnak'] = 1
        living_parent['fakta_kasus']['jumlahAnakPerempuan'] = 1
        result = calculate_inheritance(living_parent, self.service)
        self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)
        self.assertNotIn('KasusPenggantiKHI185PerluReview', result['penanda_kasus'])
        self.assertNotIn('pembagian', result)

    def test_api_policy_review_never_leaks_nominal(self):
        from fastapi.testclient import TestClient
        from backend.main import app
        client = TestClient(app)
        normal = client.post('/api/warisan', json=core_case(['anak_perempuan'], amount=120)).json()
        self.assertEqual(normal['status'], 'SUCCESS', normal)
        self.assertEqual(normal['pembagian_individual'][0]['nominal'], 120)
        data = core_case(['anak_perempuan'])
        data['ahli_waris'][0]['hidup_saat_pewaris_wafat'] = False
        data['fakta_kasus']['jumlahAnak'] = 0
        data['fakta_kasus']['jumlahAnakPerempuan'] = 0
        data['ahli_waris'].append(dict(data['ahli_waris'][0], id='grandchild',
            hidup_saat_pewaris_wafat=True, hubungan='cucu_laki_laki_garis_putri',
            jenis_kelamin='laki_laki', generasi=2, melalui_anak_id='p0'))
        data['kebijakan_hukum'] = 'KHI_PASAL185_REVIEW'
        review = client.post('/api/warisan', json=data).json()
        self.assertEqual(review['status'], 'NEEDS_EXPERT_REVIEW', review)
        self.assertIn('KasusPenggantiKHI185PerluReview', review['penanda_kasus'])
        self.assertNotIn('pembagian', review)


if __name__ == '__main__':
    unittest.main()
