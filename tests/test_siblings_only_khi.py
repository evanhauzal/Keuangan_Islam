"""Final siblings-only KHI 181/182/193: positive, negative, API and OWL source."""
import unittest

from fastapi.testclient import TestClient
from rdflib import Graph

from backend.main import app
from engine.jena_service import JenaService
from engine.warisan import calculate_inheritance
from scripts.add_siblings_only_khi_policy import build
from tests.test_tahap3c import core_case


def sibling_case(relations, amount=120_000_000):
    data = core_case(relations, amount=amount)
    for person in data['ahli_waris']:
        if person['hubungan'].endswith('laki_laki'):
            person['jenis_kelamin'] = 'laki_laki'
    facts = data['fakta_kasus']
    facts.update(jumlahNenekPenerimaLayak=0, kondisiNenekSudahDiverifikasi=True,
                 jumlahSaudaraKandungLakiLaki=relations.count('saudara_kandung_laki_laki'),
                 jumlahSaudaraKandungPerempuan=relations.count('saudara_kandung_perempuan'),
                 jumlahSaudaraSeayahLakiLaki=relations.count('saudara_seayah_laki_laki'),
                 jumlahSaudaraSeayahPerempuan=relations.count('saudara_seayah_perempuan'),
                 jumlahSaudaraSeibuTotal=sum(x.startswith('saudara_seibu_') for x in relations))
    return data


class SiblingsOnlyKhi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        if not cls.service.check_connection():
            raise unittest.SkipTest('Fuseki tidak tersedia')

    def test_migration_graph_matches_active_owl(self):
        self.assertEqual(len(build() - Graph().parse('HIKMAH_SROIQD_Warisan_Tahap2.owl')), 0)

    def test_only_siblings_receive_all_and_rounding_reconciles(self):
        examples = (
            ['saudara_kandung_laki_laki'], ['saudara_kandung_laki_laki'] * 3,
            ['saudara_kandung_perempuan'], ['saudara_kandung_perempuan'] * 3,
            ['saudara_seayah_laki_laki'], ['saudara_seayah_perempuan'] * 2,
            ['saudara_seibu_laki_laki'],
            ['saudara_seibu_laki_laki', 'saudara_seibu_perempuan'],
        )
        for relations in examples:
            with self.subTest(relations=relations):
                result = calculate_inheritance(sibling_case(relations, amount=101), self.service)
                self.assertEqual(result['status'], 'SUCCESS', result)
                self.assertEqual(len(result['pembagian_individual']), len(relations))
                self.assertEqual(sum(x['nominal'] for x in result['pembagian_individual']), 101)
                self.assertTrue(all(x['sources'] and x['decision_status'] == 'FINAL'
                                    for x in result['decisions']))
                self.assertFalse(self.service.execute_query(
                    f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])

    def test_missing_facts_or_mixed_line_never_promotes_a_candidate(self):
        for change in (
            lambda d: d['fakta_kasus'].pop('jumlahSaudaraSeayahPerempuan'),
            lambda d: d['fakta_kasus'].update(kondisiNenekSudahDiverifikasi=False),
            lambda d: d.update(ada_ahli_waris_lain=True),
            lambda d: d['fakta_kasus'].update(jumlahIstri=1),
        ):
            data = sibling_case(['saudara_kandung_perempuan'])
            change(data)
            result = calculate_inheritance(data, self.service)
            self.assertNotEqual(result['status'], 'SUCCESS', result)
            self.assertNotIn('pembagian_individual', result)
        mixed = sibling_case(['saudara_kandung_perempuan', 'saudara_seayah_perempuan'])
        result = calculate_inheritance(mixed, self.service)
        self.assertNotEqual(result['status'], 'SUCCESS', result)

    def test_api_full_brother_and_maternal_mixed(self):
        client = TestClient(app)
        for relations, expected in ((['saudara_kandung_laki_laki'], [120_000_000]),
                                    (['saudara_seibu_laki_laki', 'saudara_seibu_perempuan'],
                                     [60_000_000, 60_000_000])):
            result = client.post('/api/warisan', json=sibling_case(relations)).json()
            self.assertEqual(result['status'], 'SUCCESS', result)
            self.assertEqual([x['nominal'] for x in result['pembagian_individual']], expected)


if __name__ == '__main__':
    unittest.main()
