"""Live Fuseki evidence: narrowly final KHI 181/182 + Tirmidhi 2027."""
import copy
import unittest
import uuid
from collections import Counter
from pathlib import Path

from fastapi.testclient import TestClient
from rdflib import Graph, RDF, RDFS, Namespace
from rdflib.collection import Collection
from backend.main import app
from engine.jena_service import JenaService, KBR
from engine.warisan import build_individual_facts, calculate_inheritance
from tests.test_tahap3c import core_case


def balanced(grandmothers=('nenek_dari_ibu',), amount=120):
    data=core_case(['saudara_seibu_laki_laki','saudara_seibu_perempuan',
                    'saudara_kandung_perempuan',*grandmothers],amount=amount)
    data['ahli_waris'][0]['jenis_kelamin']='laki_laki'
    data['fakta_kasus'].update(jumlahSaudaraSeibuTotal=2,
        jumlahSaudaraKandungPerempuan=1,jumlahNenekPenerimaLayak=len(grandmothers),
        kondisiNenekSudahDiverifikasi=True)
    return data


class Ontology3ESafety(unittest.TestCase):
    def test_no_swrl_atom_is_shared_between_final_rules(self):
        graph=Graph().parse(Path(__file__).resolve().parent.parent/'HIKMAH_SROIQD_Warisan_Tahap2.owl')
        swrl=Namespace('http://www.w3.org/2003/11/swrl#')
        seen=Counter()
        for rule in graph.subjects(RDF.type,swrl.Imp):
            if str(graph.value(rule,RDFS.label)).startswith(('WR53_','WR54_','WR55_','WR56_')):
                for predicate in (swrl.body,swrl.head):
                    seen.update(Collection(graph,graph.value(rule,predicate)))
        self.assertTrue(seen)
        self.assertEqual([str(atom) for atom,count in seen.items() if count!=1],[])


class LiveTahap3E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service=JenaService()
        if not cls.service.check_connection() or not cls.service.execute_query(
                f'ASK {{ <{KBR}KasusSaudaraNenekSeimbangFinal> <{KBR}statusValidasiKebijakan> "FINAL_TERBATAS" }}')['boolean']:
            raise unittest.SkipTest('Fuseki tidak memuat ontologi 3E')

    def test_final_one_or_two_grandmothers_collective(self):
        for grandmothers,expected in ((('nenek_dari_ibu',),[20,20,60,20]),
                                      (('nenek_dari_ayah',),[20,20,60,20]),
                                      (('nenek_dari_ibu','nenek_dari_ayah'),[20,20,60,10,10])):
            with self.subTest(lines=grandmothers):
                result=calculate_inheritance(balanced(grandmothers),self.service)
                self.assertEqual(result['status'],'SUCCESS',result)
                self.assertEqual(result['metode_pembagian'],'furudh')
                self.assertEqual([p['nominal'] for p in result['pembagian_individual']],expected)
                self.assertEqual([p['bagian_total'] for p in result['pembagian']],['1/3','1/2','1/6'])
                self.assertEqual(result['total_distribusi'],120)
                self.assertTrue(result['valid'])
                self.assertTrue(all(p['status_data']=='FINAL' for p in result['kandidat']))
                self.assertFalse(self.service.execute_query(f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])

    def test_live_sparql_metadata_and_cleanup(self):
        data=balanced(('nenek_dari_ibu','nenek_dari_ayah'))
        uri='urn:hikmah:case:'+uuid.uuid4().hex
        try:
            self.service.insert_facts(build_individual_facts(data,uri))
            rows=self.service.get_inferences(uri)
            self.assertIn(KBR+'KasusSaudaraNenekSeimbangFinal',{r['class'] for r in rows})
            decisions=self.service.get_relative_decisions(uri)
            actual={r['class'][len(KBR):] for r in decisions if r.get('status')=='FINAL_TERBATAS'}
            self.assertEqual(actual,{'HakFinalSaudaraSeibuKolektif3E','HakFinalSaudariKandung3E',
                                     'HakFinalNenekKolektif3E'})
            for row in decisions:
                if row.get('status')=='FINAL_TERBATAS':
                    self.assertTrue(all(row.get(k) for k in ('code','pembilang','penyebut','role','source','reference')))
        finally:
            self.service.delete_case(uri)
        self.assertFalse(self.service.execute_query(f'ASK {{ <{uri}> ?p ?o }}')['boolean'])

    def test_missing_or_conflicting_facts_cannot_finalize(self):
        mutations=(
            lambda d: d['fakta_kasus'].pop('jumlahSaudaraSeayahPerempuan'),
            lambda d: d['fakta_kasus'].pop('jumlahNenekPenerimaLayak'),
            lambda d: d['fakta_kasus'].update(kondisiNenekSudahDiverifikasi=False),
            lambda d: d['fakta_kasus'].update(jumlahSaudaraSeibuTotal=1),
            lambda d: d['fakta_kasus'].update(jumlahNenekPenerimaLayak=2),
            lambda d: d.update(ada_ahli_waris_lain=True),
            lambda d: d['ahli_waris'][2].update(hubungan_keluarga_terverifikasi=False),
            lambda d: d['ahli_waris'][3].update(penghalang_waris=True),
            lambda d: d['fakta_kasus'].update(ayahHidup=True),
            lambda d: d['fakta_kasus'].update(kakekDariAyahHidup=True),
            lambda d: d['fakta_kasus'].update(adaWasiatTerverifikasi=True),
            lambda d: d.update(kebijakan_hukum='SUNNI_KLASIK_REVIEW'))
        for index,mutation in enumerate(mutations):
            with self.subTest(mutation=index):
                data=balanced()
                mutation(data)
                result=calculate_inheritance(data,self.service)
                self.assertNotEqual(result['status'],'SUCCESS',result)
                self.assertNotIn('pembagian',result)
        for extra in ('ibu','ayah','anak_laki_laki','kakek_dari_ayah',
                      'saudara_kandung_laki_laki','saudara_seayah_perempuan'):
            with self.subTest(blocker=extra):
                data=balanced()
                other=copy.deepcopy(data['ahli_waris'][2]);other.update(id='extra',hubungan=extra)
                if extra in ('ayah','kakek_dari_ayah','anak_laki_laki','saudara_kandung_laki_laki'):
                    other['jenis_kelamin']='laki_laki'
                data['ahli_waris'].append(other)
                f=data['fakta_kasus']
                if extra=='ibu': f['ibuHidup']=True
                elif extra=='ayah': f['ayahHidup']=True
                elif extra=='kakek_dari_ayah': f['kakekDariAyahHidup']=True
                elif extra=='anak_laki_laki': f.update(jumlahAnak=1,jumlahAnakLakiLaki=1)
                elif extra=='saudara_kandung_laki_laki':f['jumlahSaudaraKandungLakiLaki']=1
                else:f['jumlahSaudaraSeayahPerempuan']=1
                result=calculate_inheritance(data,self.service)
                self.assertNotEqual(result['status'],'SUCCESS',result)
                self.assertNotIn('pembagian',result)

    def test_absent_grandmother_radd_and_duplicate_lines_stay_candidate(self):
        for relations in ((),('nenek_dari_ibu','nenek_dari_ibu')):
            with self.subTest(relations=relations):
                result=calculate_inheritance(balanced(relations),self.service)
                self.assertNotEqual(result['status'],'SUCCESS',result)
                self.assertNotIn('pembagian',result)
        data=balanced()
        data['ahli_waris'][0]['hidup_saat_pewaris_wafat']=False
        data['fakta_kasus']['jumlahSaudaraSeibuTotal']=1
        result=calculate_inheritance(data,self.service)
        self.assertNotEqual(result['status'],'SUCCESS',result)

    def test_single_siblings_and_seayah_ashabah_have_closed_final_decisions(self):
        # WR27/29/32/33/31/35 alone are classifications; WR63 is a closed
        # final decision only when every other category is verified absent.
        for relations,expected in (
            (['saudara_seibu_perempuan'], 'BagianSaudaraSeibuTunggal'),
            (['saudara_kandung_perempuan'], 'BagianSaudaraKandungPerempuanSetengah'),
            (['saudara_kandung_perempuan','saudara_kandung_perempuan'],
                'BagianSaudaraKandungPerempuanDuaPertigaKolektif'),
            (['saudara_seayah_perempuan'], 'BagianSaudaraSeayahPerempuanSetengah'),
            (['saudara_seayah_perempuan','saudara_seayah_perempuan'],
                'BagianSaudaraSeayahPerempuanDuaPertigaKolektif'),
            (['saudara_kandung_laki_laki'], 'SaudaraKandungLakiLakiAshabahBinafsihi'),
            (['saudara_seayah_laki_laki'], 'SaudaraSeayahLakiLakiAshabahBinafsihi'),
        ):
            with self.subTest(relations=relations):
                data=core_case(relations)
                for person in data['ahli_waris']:
                    if person['hubungan'].endswith('laki_laki'):
                        person['jenis_kelamin']='laki_laki'
                f=data['fakta_kasus']
                for relation,field in (('saudara_seibu_perempuan','jumlahSaudaraSeibuTotal'),
                    ('saudara_kandung_perempuan','jumlahSaudaraKandungPerempuan'),
                    ('saudara_seayah_perempuan','jumlahSaudaraSeayahPerempuan'),
                    ('saudara_kandung_laki_laki','jumlahSaudaraKandungLakiLaki'),
                    ('saudara_seayah_laki_laki','jumlahSaudaraSeayahLakiLaki')):
                    f[field]=relations.count(relation)
                if 'nenek_dari_ibu' not in relations:
                    f.update(jumlahNenekPenerimaLayak=0,kondisiNenekSudahDiverifikasi=True)
                result=calculate_inheritance(data,self.service)
                self.assertEqual(result['status'],'SUCCESS',result)
                self.assertEqual(sum(p['nominal'] for p in result['pembagian_individual']),120)
                self.assertTrue(any(expected in p['kelas_inferensi'] for p in result['kandidat']),result)
                f['kondisiNenekSudahDiverifikasi']=False
                rejected=calculate_inheritance(data,self.service)
                self.assertNotEqual(rejected['status'],'SUCCESS',rejected)
                self.assertNotIn('pembagian',rejected)

    def test_missing_decisions_and_conflicting_metadata_fail_closed(self):
        class Hide(JenaService):
            def get_relative_decisions(self,uri):
                return [r for r in super().get_relative_decisions(uri)
                        if r['class']!=KBR+'HakFinalNenekKolektif3E']
        class Contradict(JenaService):
            def get_relative_decisions(self,uri):
                rows=super().get_relative_decisions(uri)
                for r in rows:
                    if r['class']==KBR+'HakFinalNenekKolektif3E':
                        r['pembilang']='2'
                return rows
        for service in (Hide(),Contradict()):
            result=calculate_inheritance(balanced(),service)
            self.assertNotEqual(result['status'],'SUCCESS',result)
            self.assertNotIn('pembagian',result)

    def test_api_and_fractional_rupiah_rounding(self):
        client=TestClient(app)
        data=balanced(('nenek_dari_ibu','nenek_dari_ayah'),amount=121)
        reply=client.post('/api/warisan',json=data)
        self.assertEqual(reply.status_code,200)
        result=reply.json()
        self.assertEqual(result['status'],'SUCCESS',result)
        self.assertEqual(sum(p['nominal'] for p in result['pembagian_individual']),121)
        self.assertEqual(sum(p['nominal'] for p in result['pembagian_individual'][3:]),20)
        data['fakta_kasus'].pop('jumlahSaudaraSeayahLakiLaki')
        denied=client.post('/api/warisan',json=data).json()
        self.assertNotEqual(denied['status'],'SUCCESS')
        self.assertNotIn('pembagian',denied)


if __name__=='__main__':
    unittest.main()
