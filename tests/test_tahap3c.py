"""KHI-backed final cases and fail-closed alternatives. Live tests use Fuseki."""
import copy
import unittest
import uuid

from rdflib import Literal, URIRef, XSD

from engine.jena_service import JenaError, JenaService, KBR
from engine.warisan import build_individual_facts, calculate_inheritance
from tests.test_tahap2 import sample


def core_case(relations, gender='laki_laki', amount=120):
    data = sample()
    data['jenis_kelamin_pewaris'] = gender
    data['aset'][0]['nilai_rupiah'] = amount
    data['ahli_waris'] = [dict(id=f'p{i}', hubungan=relation,
        jenis_kelamin=('laki_laki' if relation in ('suami','ayah','anak_laki_laki') else 'perempuan'),
        hidup_saat_pewaris_wafat=True, hubungan_keluarga_terverifikasi=True,
        penghalang_waris=False) for i, relation in enumerate(relations)]
    zero = ('jumlahAnak', 'jumlahAnakLakiLaki', 'jumlahAnakPerempuan', 'jumlahIstri', 'jumlahSuami',
            'jumlahCucuLakiLakiGarisPutra', 'jumlahCucuPerempuanGarisPutra',
            'jumlahSaudaraKandungLakiLaki', 'jumlahSaudaraKandungPerempuan',
            'jumlahSaudaraSeayahLakiLaki', 'jumlahSaudaraSeayahPerempuan', 'jumlahSaudaraSeibuTotal')
    facts = dict.fromkeys(zero, 0)
    facts.update(faktaSilsilahLengkap=True, ayahHidup='ayah' in relations,
                 ibuHidup='ibu' in relations, kakekDariAyahHidup=False,
                 adaHartaBersama=False, adaWasiatTerverifikasi=False,
                 jumlahIstri=relations.count('istri'), jumlahSuami=relations.count('suami'),
                 jumlahAnakLakiLaki=relations.count('anak_laki_laki'),
                 jumlahAnakPerempuan=relations.count('anak_perempuan'),
                 jumlahAnak=sum(r.startswith('anak_') for r in relations))
    data['fakta_kasus'] = facts
    return data


class LiveKhi3C(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        try:
            if not cls.service.check_connection() or not cls.service.execute_query(
                f'ASK {{ <{KBR}RaddKHI193TanpaPasangan> <{KBR}dasarHukumKHI> ?v }}')['boolean']:
                raise unittest.SkipTest('Fuseki belum menjalankan ontology Tahap 3C')
        except JenaError as exc:
            raise unittest.SkipTest(f'Fuseki unavailable: {exc}')

    def test_umariyatain_khi_with_husband_and_wife(self):
        for relatives, gender, expected in (
            (['suami','ibu','ayah'], 'perempuan', {'p0':60,'p1':20,'p2':40}),
            (['istri','ibu','ayah'], 'laki_laki', {'p0':30,'p1':30,'p2':60}),
        ):
            with self.subTest(relatives=relatives):
                result = calculate_inheritance(core_case(relatives, gender), self.service)
                self.assertEqual(result['status'], 'SUCCESS', result)
                self.assertEqual({p['id']: p['nominal'] for p in result['pembagian_individual']}, expected)
                self.assertEqual(sum(expected.values()), result['total_distribusi'])
                self.assertFalse(self.service.execute_query(
                    f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])

    def test_radd_without_spouse_is_collective_and_exact(self):
        for relatives, expected in (
            (['anak_perempuan','anak_perempuan'], {'p0':60,'p1':60}),
            (['ibu','anak_perempuan'], {'p0':30,'p1':90}),
        ):
            with self.subTest(relatives=relatives):
                result = calculate_inheritance(core_case(relatives), self.service)
                self.assertEqual(result['status'], 'SUCCESS', result)
                self.assertEqual(result['metode_pembagian'], 'radd')
                self.assertEqual({p['id']: p['nominal'] for p in result['pembagian_individual']}, expected)
                self.assertEqual(sum(p['nominal'] for p in result['pembagian_individual']), 120)

    def test_partner_radd_father_with_daughter_and_no_spouse_policy(self):
        for relatives in (['istri','anak_perempuan'], ['ayah','anak_perempuan'], ['ayah','ibu']):
            with self.subTest(relatives=relatives):
                result = calculate_inheritance(core_case(relatives), self.service)
                self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)
                self.assertNotIn('pembagian', result)
        data = core_case(['istri','istri','ibu','ayah'])
        result = calculate_inheritance(data, self.service)
        self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)

    def test_missing_policy_inference_and_conflicting_counts(self):
        data = core_case(['suami','ibu','ayah'], 'perempuan')
        class HidePolicy(JenaService):
            def get_inferences(self, uri):
                return [row for row in super().get_inferences(uri)
                        if row['class'] != KBR+'KasusUmariyatainKHI']
        result = calculate_inheritance(data, HidePolicy())
        self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)
        self.assertNotIn('pembagian', result)
        wrong = copy.deepcopy(data)
        wrong['fakta_kasus']['jumlahSuami'] = 0
        self.assertEqual(calculate_inheritance(wrong, self.service)['status'], 'INFERENCE_CONFLICT')

    def test_wr39_requires_father_lineage_and_generation(self):
        data = sample()
        child = dict(data['ahli_waris'][0], id='gc', hubungan='cucu_laki_laki_garis_putra',
                     jenis_kelamin='laki_laki', generasi=2, melalui_anak_id='parent')
        parent = dict(child, id='parent', hubungan='anak_laki_laki',
                      hidup_saat_pewaris_wafat=False)
        data['ahli_waris'] = [child, parent]
        data['fakta_kasus'] = dict(faktaSilsilahLengkap=True, jumlahAnakLakiLaki=0,
            jumlahCucuLakiLakiGarisPutra=1, kondisiGenerasiCucuTerverifikasi=True)
        for mutation, expected in ((None, True), ('edge', False), ('generation', False),
                                   ('parent', False)):
            with self.subTest(mutation=mutation):
                uri = 'urn:hikmah:case:' + uuid.uuid4().hex
                facts = build_individual_facts(data, uri)
                person, father = URIRef(uri+':kerabat:gc'), URIRef(uri+':kerabat:parent')
                if mutation == 'edge': facts.remove((person, URIRef(KBR+'melaluiAnakTercatat'), father))
                if mutation == 'generation':
                    facts.remove((person, URIRef(KBR+'generasiKeturunan'), Literal(2, datatype=XSD.integer)))
                    facts.add((person, URIRef(KBR+'generasiKeturunan'), Literal(3, datatype=XSD.integer)))
                if mutation == 'parent':
                    facts.remove((father, URIRef(KBR+'hubunganKeluargaTerverifikasi'), Literal(True, datatype=XSD.boolean)))
                try:
                    self.service.insert_facts(facts)
                    rows = self.service.get_relative_inferences(uri)
                    inferred = {r['class'] for r in rows if r['relative'] == str(person)}
                    self.assertEqual(KBR+'CucuLakiLakiGarisPutraAshabah' in inferred, expected)
                finally:
                    self.service.delete_case(uri)
        safe = calculate_inheritance(data, self.service)
        self.assertNotEqual(safe['status'], 'SUCCESS')
        self.assertNotIn('pembagian', safe)

    def test_two_grandmothers_collective_candidate_not_double_final(self):
        data = sample()
        one = dict(data['ahli_waris'][0], id='mat', hubungan='nenek_dari_ibu')
        two = dict(one, id='pat', hubungan='nenek_dari_ayah')
        data['ahli_waris'] = [one, two]
        data['fakta_kasus'] = dict(faktaSilsilahLengkap=True, ibuHidup=False,
                                  jumlahNenekPenerimaLayak=2, kondisiNenekSudahDiverifikasi=True)
        for mother, expected in ((False, True), (True, False)):
            with self.subTest(mother=mother):
                trial = copy.deepcopy(data)
                if mother:
                    trial['ahli_waris'].append(dict(one, id='mother', hubungan='ibu'))
                    trial['fakta_kasus']['ibuHidup'] = True
                result = calculate_inheritance(trial, self.service)
                self.assertNotIn('pembagian', result)
                for grand in result['kandidat'][:2]:
                    self.assertEqual('BagianNenekSeperenamKolektifKandidat' in grand['kelas_inferensi'], expected)

    def test_grandfather_and_collective_sisters_are_not_entitlements(self):
        grand = sample()
        grand['ahli_waris'][0].update(id='gf', hubungan='kakek_dari_ayah', jenis_kelamin='laki_laki')
        grand['ahli_waris'].append(dict(grand['ahli_waris'][0], id='son', hubungan='anak_laki_laki'))
        grand['fakta_kasus'] = dict(faktaSilsilahLengkap=True, ayahHidup=False,
            jumlahAnakLakiLaki=1, kondisiKakekSudahDiverifikasi=True)
        for father in (False, True):
            trial = copy.deepcopy(grand)
            if father:
                trial['ahli_waris'].append(dict(trial['ahli_waris'][0], id='father', hubungan='ayah'))
                trial['fakta_kasus']['ayahHidup'] = True
            result = calculate_inheritance(trial, self.service)
            self.assertNotIn('pembagian', result)
            self.assertEqual('BagianKakekSeperenamKandidat' in result['kandidat'][0]['kelas_inferensi'],
                             not father)
        sisters = sample()
        sisters['ahli_waris'] = [dict(sisters['ahli_waris'][0], id=f's{i}',
            hubungan='saudara_seayah_perempuan') for i in range(2)]
        sisters['fakta_kasus'] = dict(faktaSilsilahLengkap=True, ayahHidup=False,
            kakekDariAyahHidup=False, jumlahAnak=0, jumlahCucuLakiLakiGarisPutra=0,
            jumlahCucuPerempuanGarisPutra=0, jumlahSaudaraKandungLakiLaki=0,
            jumlahSaudaraKandungPerempuan=0, jumlahSaudaraSeayahLakiLaki=0,
            jumlahSaudaraSeayahPerempuan=2)
        result = calculate_inheritance(sisters, self.service)
        self.assertNotIn('pembagian', result)
        self.assertTrue(all('BagianSaudaraSeayahPerempuanDuaPertigaKolektif' in
                            p['kelas_inferensi'] for p in result['kandidat']))


if __name__ == '__main__':
    unittest.main()
