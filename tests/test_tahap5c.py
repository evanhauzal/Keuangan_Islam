"""Explicit jumhur-radd profile: real Jena inference and fail-closed boundaries."""
from fractions import Fraction
from pathlib import Path
import copy
import unittest
import uuid

from rdflib import Graph, Literal, RDF, URIRef, XSD

from engine.jena_service import JenaService, KBR
from engine.warisan import (K, WarisanError, adjudicate_kb_decisions,
                            build_individual_facts, calculate_inheritance)
from tests.test_tahap3c import core_case


def fixture(relations=('istri', 'anak_perempuan'), gender='laki_laki'):
    data = core_case(relations, gender, 120_000_000)
    data['fakta_kasus'].update(jumlahNenekPenerimaLayak=0, kondisiNenekSudahDiverifikasi=True)
    data['kebijakan_hukum'] = 'SUNNI_JUMHUR_RADD'
    return data


class JumhurRadd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        if not cls.service.check_connection() or not cls.service.execute_query(
                f'ASK {{ <{KBR}RaddJumhurFinal5C> <{KBR}statusKeputusan> "FINAL" }}')['boolean']:
            raise unittest.SkipTest('Jena belum memuat OWL dan rules Tahap 5C')

    def test_rule_inventory_and_idempotent_migration_contract(self):
        ontology = Graph().parse(Path(__file__).resolve().parent.parent / 'HIKMAH_SROIQD_Warisan_Tahap2.owl')
        swrl = URIRef('http://www.w3.org/2003/11/swrl#Imp')
        self.assertEqual(len(set(ontology.subjects(RDF.type, swrl))), 104)
        self.assertEqual(ontology.value(K.RaddKHI193TanpaPasangan, K.profilKeputusanRadd), Literal('KHI_REVIEW'))

    def test_jena_proves_fixed_exclusion_and_pool(self):
        d = fixture()
        uri = 'urn:hikmah:case:' + uuid.uuid4().hex
        case = URIRef(uri)
        try:
            self.service.insert_facts(build_individual_facts(d, uri))
            before = {r['class'] for r in self.service.get_inferences(uri)}
            self.assertIn(KBR+'BagianIstriSeperdelapan', before)
            self.assertIn(KBR+'BagianAnakPerempuanTunggal', before)
            self.assertIn(KBR+'KasusRaddJumhurTertutup5C', before)
            second = Graph()
            for p,v,dt in ((K.bagianTetapSelesai,True,XSD.boolean),
                           (K.pembilangBagianTetap,5,XSD.nonNegativeInteger),
                           (K.penyebutBagianTetap,8,XSD.nonNegativeInteger)):
                second.add((case,p,Literal(v,datatype=dt)))
            self.service.insert_facts(second)
            rows = self.service.get_inferences(uri)
            types = {r['class'] for r in rows}
            for name in ('RaddJumhurFinal5C', 'PasanganIstriTidakMenerimaRadd5C',
                         'PenerimaRaddAnakPerempuan','TidakAdaAshabahTercakup'):
                self.assertIn(KBR+name,types)
            for row in rows:
                if row.get('class') in {KBR+'RaddJumhurFinal5C',KBR+'PasanganIstriTidakMenerimaRadd5C'}:
                    self.assertEqual(row['decisionStatus'],'FINAL')
                    self.assertEqual(row['decisionPolicy'],'SUNNI_JUMHUR_RADD')
                    self.assertIn('Jumhur:',row['dasarHukumFikih'])
                    self.assertEqual(row['rujukanKebijakan'],
                                     'https://ejournal.uinsatu.ac.id/index.php/ahkam/article/view/2824')
            self.assertFalse(self.service.execute_query(
                f'ASK {{ <{uri}> a <{KBR}RaddKHI193TanpaPasangan> }}')['boolean'])
        finally:
            self.service.delete_case(uri)
        self.assertFalse(self.service.execute_query(f'ASK {{ <{uri}> ?p ?o }}')['boolean'])

    def test_f05_and_generalization(self):
        cases = (
            (('istri','anak_perempuan'),'laki_laki',[15_000_000,105_000_000]),
            (('suami','anak_perempuan'),'perempuan',[30_000_000,90_000_000]),
            (('istri','anak_perempuan','anak_perempuan'),'laki_laki',[15_000_000,52_500_000,52_500_000]),
            (('istri','ibu','anak_perempuan'),'laki_laki',[15_000_000,26_250_000,78_750_000]),
            (('suami','ibu','anak_perempuan'),'perempuan',[30_000_000,22_500_000,67_500_000]),
        )
        for relations, gender, amounts in cases:
            with self.subTest(relations=relations):
                r = calculate_inheritance(fixture(relations,gender),self.service)
                self.assertEqual(r['status'],'SUCCESS',r)
                self.assertEqual(r['metode_pembagian'],'radd')
                self.assertEqual({x['id']:x['nominal'] for x in r['pembagian_individual']},
                                 {f'p{i}':v for i,v in enumerate(amounts)})
                self.assertEqual(r['total_distribusi'],120_000_000)
                self.assertTrue(any(d['eligibility']=='EXCLUDED_FROM_RADD' for d in r['decisions']))
                self.assertTrue(all(d['sources'] and d['decision_status']=='FINAL' for d in r['decisions']))
                self.assertFalse(self.service.execute_query(f'ASK {{ <{r["case_uri"]}> ?p ?o }}')['boolean'])

    def test_negative_premises_and_old_policies(self):
        for mutate in (
            lambda d: d.update(kebijakan_hukum='KHI_REVIEW'),
            lambda d: d.pop('kebijakan_hukum'),
            lambda d: d['fakta_kasus'].pop('jumlahSaudaraSeayahPerempuan'),
            lambda d: d['fakta_kasus'].update(kondisiNenekSudahDiverifikasi=False),
            lambda d: d['fakta_kasus'].update(faktaSilsilahLengkap=False),
            lambda d: d['fakta_kasus'].update(jumlahNenekPenerimaLayak=1),
            lambda d: d['ahli_waris'][1].update(penghalang_waris=True),
            lambda d: d.update(ada_ahli_waris_lain=True),
        ):
            d=fixture();mutate(d)
            r=calculate_inheritance(d,self.service)
            self.assertNotEqual(r['status'],'SUCCESS',r)
            self.assertNotIn('pembagian',r)
        for relations in (('ayah','ibu'),('ayah','anak_perempuan'),
                          ('istri','ayah','anak_perempuan'),('istri','anak_laki_laki','anak_perempuan'),
                          ('istri','anak_perempuan','saudara_kandung_laki_laki')):
            with self.subTest(relations=relations):
                r=calculate_inheritance(fixture(relations),self.service)
                self.assertNotEqual(r['status'],'SUCCESS',r)
                self.assertNotIn('pembagian',r)

    def test_conflicting_radd_and_residue_fails_closed(self):
        def decision(kind,group=None,**extra):
            return dict(kind=kind,group=group,code='WRX',sources=['source'],
                        **{'class':KBR+kind},**extra)
        fixed = [decision('FIXED','spouse',fraction=Fraction(1,8),count=1),
                 decision('FIXED','daughter',fraction=Fraction(1,2),count=1)]
        exclusion = decision('RADD_EXCLUDED','spouse',count=1)
        for bad in (
            [decision('RADD'),decision('RADD_RECIPIENT','spouse'),exclusion],
            [decision('RADD'),decision('RADD_RECIPIENT','daughter'),exclusion,
             decision('RESIDUE_SINGLE','daughter',count=1)],
        ):
            with self.assertRaises(WarisanError):
                adjudicate_kb_decisions(fixed+bad,[],2)


if __name__ == '__main__':
    unittest.main()
