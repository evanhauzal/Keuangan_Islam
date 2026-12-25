"""Tahap 4 standardized KB decisions and reusable sibling rules."""
from fractions import Fraction
from pathlib import Path
import unittest

from rdflib import Graph, Namespace, RDF

from engine.jena_service import JenaError, JenaService, KBR
from engine.warisan import WarisanError, adjudicate_kb_decisions, calculate_inheritance
from tests.test_tahap3c import core_case


class Tahap4Contract(unittest.TestCase):
    def test_ontology_has_standard_decisions_and_translatable_rules(self):
        graph = Graph().parse(Path(__file__).resolve().parent.parent / 'HIKMAH_SROIQD_Warisan_Tahap2.owl')
        k = Namespace(KBR)
        swrl = Namespace('http://www.w3.org/2003/11/swrl#')
        self.assertEqual(len(set(graph.subjects(RDF.type, swrl.Imp))), 144)
        for cls in (k.BagianIstriSeperdelapan, k.HakFinalResiduAnakLakiLaki4,
                    k.HakFinalSaudaraKandungLakiLaki4, k.HakFinalSaudaraSeayahPerempuan4):
            self.assertEqual(str(graph.value(cls, k.statusKeputusan)), 'FINAL')
            self.assertIsNotNone(graph.value(cls, k.jenisKeputusanHukum))

    def test_weighted_residue_is_arithmetic_over_kb_decisions(self):
        common = dict(kind='RESIDUE_WEIGHTED', code='WRX', pool='pool',
                      sources=['source'], **{'class': KBR + 'Decision'})
        decisions = [
            dict(common, group='male', role='male', label='Male', count=1, weight=2),
            dict(common, group='female', role='female', label='Female', count=2, weight=1),
        ]
        shares, method, blocked, codes = adjudicate_kb_decisions(decisions, [], 3)
        self.assertEqual(method, 'ashabah')
        self.assertEqual({s['group_id']: s['bagian'] for s in shares},
                         {'male': Fraction(1, 2), 'female': Fraction(1, 2)})
        self.assertEqual(blocked, [])
        self.assertEqual(codes, ['WRX'])

    def test_incomplete_kb_never_creates_residue(self):
        mother = dict(kind='FIXED', code='WRX', group='mother', role='mother',
                      label='Mother', count=1, fraction=Fraction(1, 3), sources=['source'],
                      **{'class': KBR + 'OnlyMother'})
        with self.assertRaises(WarisanError) as caught:
            adjudicate_kb_decisions([mother], [], 2)
        self.assertEqual(caught.exception.status, 'NEEDS_EXPERT_REVIEW')


class Tahap4LiveSiblingRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        try:
            if not cls.service.check_connection() or not cls.service.execute_query(
                    f'ASK {{ <{KBR}HakFinalSaudaraKandungLakiLaki4> <{KBR}statusKeputusan> "FINAL" }}')['boolean']:
                raise unittest.SkipTest('Fuseki tidak memuat ontologi Tahap 4')
        except JenaError as exc:
            raise unittest.SkipTest('Fuseki tidak tersedia: ' + str(exc))

    def sibling_case(self, line):
        relations = [f'saudara_{line}_laki_laki', f'saudara_{line}_perempuan',
                     f'saudara_{line}_perempuan']
        data = core_case(relations, amount=120)
        for person in data['ahli_waris']:
            if person['hubungan'].endswith('laki_laki'):
                person['jenis_kelamin'] = 'laki_laki'
        field = 'Kandung' if line == 'kandung' else 'Seayah'
        data['fakta_kasus'].update({
            f'jumlahSaudara{field}LakiLaki': 1,
            f'jumlahSaudara{field}Perempuan': 2,
            'jumlahNenekPenerimaLayak': 0,
            'kondisiNenekSudahDiverifikasi': True,
        })
        return data

    def test_kandung_and_seayah_binafsihi_bilghair_2_to_1(self):
        for line in ('kandung', 'seayah'):
            with self.subTest(line=line):
                result = calculate_inheritance(self.sibling_case(line), self.service)
                self.assertEqual(result['status'], 'SUCCESS', result)
                self.assertEqual([p['nominal'] for p in result['pembagian_individual']], [60, 30, 30])
                self.assertEqual(result['metode_pembagian'], 'ashabah')
                self.assertTrue(all(d['decision_status'] == 'FINAL' for d in result['decisions']))
                self.assertTrue(all(d['sources'] for d in result['decisions']))
                self.assertFalse(self.service.execute_query(
                    f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])

    def test_missing_closed_world_premise_stays_review(self):
        data = self.sibling_case('kandung')
        data['fakta_kasus']['kondisiNenekSudahDiverifikasi'] = False
        result = calculate_inheritance(data, self.service)
        self.assertNotEqual(result['status'], 'SUCCESS', result)
        self.assertNotIn('pembagian', result)
        self.assertNotIn('KasusSaudaraKandungAshabahFinal4', result['penanda_kasus'])


if __name__ == '__main__':
    unittest.main()
