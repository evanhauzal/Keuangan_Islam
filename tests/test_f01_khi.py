"""KHI ayah + ibu only: approved app policy (177/178/193), closed and audited."""
import unittest

from fastapi.testclient import TestClient
from rdflib import Graph, Namespace, RDF

from backend.main import app
from engine.jena_service import JenaError, JenaService, KBR
from engine.warisan import calculate_inheritance
from scripts.add_f01_khi_policy import build
from tests.test_tahap3c import core_case


def f01(amount=120_000_000):
    data = core_case(['ayah', 'ibu'], amount=amount)
    data['fakta_kasus'].update(jumlahNenekPenerimaLayak=0,
                               kondisiNenekSudahDiverifikasi=True)
    return data


class F01Khi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        try:
            if not cls.service.check_connection():
                raise unittest.SkipTest('Fuseki tidak tersedia')
            if not cls.service.execute_query(
                    f'ASK {{ <{KBR}BagianAyahSepertigaF01KHI> <{KBR}statusKeputusan> "FINAL" }}')['boolean']:
                raise unittest.SkipTest('Fuseki perlu restart untuk memuat WR62')
        except JenaError as exc:
            raise unittest.SkipTest(str(exc))

    def test_owl_fragment_reproducible_and_five_rules_present(self):
        graph = Graph().parse('HIKMAH_SROIQD_Warisan_Tahap2.owl')
        fragment = build()
        self.assertEqual(len(set(fragment.subjects(
            RDF.type, Namespace('http://www.w3.org/2003/11/swrl#').Imp))), 5)
        self.assertEqual(len(fragment - graph), 0, 'Migrasi F01 dan OWL aktif berbeda.')
        self.assertIn((Namespace(KBR).BagianAyahSepertigaF01KHI,
                       Namespace(KBR).statusKeputusan, None), graph)

    def test_live_nominal_exact_decisions_and_cleanup(self):
        for amount in (120_000_000, 101):
            with self.subTest(amount=amount):
                result = calculate_inheritance(f01(amount), self.service)
                self.assertEqual(result['status'], 'SUCCESS', result)
                self.assertTrue(result['valid'])
                self.assertEqual(result['metode_pembagian'], 'radd')
                self.assertEqual(sum(x['nominal'] for x in result['pembagian_individual']), amount)
                if amount == 120_000_000:
                    self.assertEqual({p['id']: p['nominal'] for p in result['pembagian_individual']},
                                     {'p0': 60_000_000, 'p1': 60_000_000})
                self.assertTrue(all(x['decision_status'] == 'FINAL' and x['sources']
                                    for x in result['decisions']))
                self.assertEqual({x['group_id'] for x in result['decisions']
                                  if x['share_type'] == 'RADD_RECIPIENT'}, {'ayah', 'ibu'})
                self.assertFalse(self.service.execute_query(
                    f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])

    def test_negative_unverified_or_additional_relatives_fail_closed(self):
        for modify in (
            lambda d: d['fakta_kasus'].pop('kondisiNenekSudahDiverifikasi'),
            lambda d: d['fakta_kasus'].update(jumlahNenekPenerimaLayak=1),
            lambda d: d['fakta_kasus'].update(jumlahSaudaraKandungLakiLaki=1),
            lambda d: d['fakta_kasus'].update(adaHartaBersama=True),
            lambda d: d.update(ada_sengketa_atau_kondisi_khusus=True),
        ):
            data = f01()
            modify(data)
            result = calculate_inheritance(data, self.service)
            self.assertNotEqual(result['status'], 'SUCCESS', result)
            self.assertNotIn('pembagian_individual', result)
        data = core_case(['ayah', 'ibu', 'anak_perempuan'])
        data['fakta_kasus'].update(jumlahNenekPenerimaLayak=0,
                                   kondisiNenekSudahDiverifikasi=True)
        result = calculate_inheritance(data, self.service)
        self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)
        other_policy = f01()
        other_policy['kebijakan_hukum'] = 'SUNNI_JUMHUR_RADD'
        result = calculate_inheritance(other_policy, self.service)
        self.assertNotEqual(result['status'], 'SUCCESS', result)
        self.assertNotIn('pembagian_individual', result)

    def test_api_f01_and_no_simulation_dropdown_policy(self):
        client = TestClient(app)
        result = client.post('/api/warisan', json=f01()).json()
        self.assertEqual(result['status'], 'SUCCESS', result)
        self.assertEqual({p['id']: p['nominal'] for p in result['pembagian_individual']},
                         {'p0': 60_000_000, 'p1': 60_000_000})
        rejected = f01()
        rejected['kebijakan_hukum'] = 'SIMULASI_AKADEMIK'
        self.assertEqual(client.post('/api/warisan', json=rejected).json()['status'], 'INVALID_INPUT')


if __name__ == '__main__':
    unittest.main()
