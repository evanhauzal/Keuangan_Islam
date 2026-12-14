"""Static safety checks and a mock-service contract; not a substitute for Fuseki."""
import tempfile
import unittest
from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal, URIRef, XSD

from engine.warisan import build_individual_facts, calculate_inheritance
from engine.jena_service import KBR
from engine.jena_service import JenaService, JenaError
from scripts.swrl_to_jena import SWRL, convert, translate, TranslationError

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
K = Namespace(KBR)


def sample():
    return {'jenis_kelamin_pewaris': 'laki_laki', 'aset': [{'nama': 'Tunai', 'jenis': 'uang', 'nilai_rupiah': 120}],
            'utang': [], 'biaya_jenazah': 0, 'kewajiban_lain_terverifikasi': 0,
            'aset_milik_pewaris_terverifikasi': True, 'ada_ahli_waris_lain': False,
            'ada_sengketa_atau_kondisi_khusus': False, 'kebijakan_hukum': 'KHI_REVIEW',
            'ahli_waris': [{'id': 'nenek1', 'hubungan': 'nenek_dari_ibu', 'jenis_kelamin': 'perempuan',
                            'hidup_saat_pewaris_wafat': True, 'hubungan_keluarga_terverifikasi': True,
                            'penghalang_waris': False}], 'fakta_kasus': {'faktaSilsilahLengkap': True,
            'ibuHidup': False, 'jumlahNenekPenerimaLayak': 1, 'kondisiNenekSudahDiverifikasi': True}}


class StaticTahap2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = Graph().parse(SOURCE, format='xml')

    def test_rules_all_unique_and_translatable(self):
        rules = list(self.g.subjects(RDF.type, SWRL.Imp))
        names = [convert(self.g, rule)[0] for rule in rules]
        # Tahap 3C adds three policy guards and two collective grandmother candidates;
        # Tahap 3D adds one review-only KHI 185 marker. None removes prior rules.
        # Tahap 4 adds eleven reusable final-decision rules (WR57-WR60).
        self.assertEqual(len(rules), 104)
        self.assertEqual(len(set(names)), 104)
        self.assertEqual(len([n for n in names if n.startswith('WR32_')]), 1)
        with tempfile.TemporaryDirectory() as directory:
            result = translate(SOURCE, Path(directory) / 'translator-test.rules')
            self.assertEqual(result['source_rules'], result['translated'])

    def test_bad_atom_fails_closed(self):
        g = Graph()
        g += self.g
        rule = next(r for r in g.subjects(RDF.type, SWRL.Imp) if str(g.value(r, RDFS.label)) == 'WR32_SeayahPerempuanTunggal')
        body = g.value(rule, SWRL.body)
        atom = g.value(body, RDF.first)
        g.set((atom, SWRL.classPredicate, K.ClassTidakDikenal))
        with self.assertRaises(TranslationError):
            convert(g, rule)

    def test_baseline_rules_unchanged(self):
        baseline = Graph().parse(ROOT/'audit/backups/quran_kbr_keuangan_islam_swrl.baseline-20261123.owl')
        old = {name:text for name,text in (convert(baseline,r) for r in baseline.subjects(RDF.type,SWRL.Imp))}
        new = {name:text for name,text in (convert(self.g,r) for r in self.g.subjects(RDF.type,SWRL.Imp))}
        self.assertEqual(len(old),31)
        self.assertEqual({name:new.get(name) for name in old},old)

    def test_numeric_count_guards_are_not_boolean(self):
        from rdflib.collection import Collection
        for rule in self.g.subjects(RDF.type,SWRL.Imp):
            for atom in Collection(self.g,self.g.value(rule,SWRL.body)):
                prop, value = self.g.value(atom,SWRL.propertyPredicate), self.g.value(atom,SWRL.argument2)
                if prop is not None and str(prop).startswith(KBR+'jumlah') and isinstance(value,Literal):
                    self.assertNotEqual(value.datatype,XSD.boolean, str(self.g.value(rule,RDFS.label)))

    def test_axioms_present_and_unwanted_hierarchy_absent(self):
        g = self.g
        self.assertIn((K.subKategoriAset, RDF.type, OWL.TransitiveProperty), g)
        self.assertIn((K.memilikiAset, RDFS.subPropertyOf, K.melibatkanAset), g)
        self.assertIn((K.asetMilikKasus, OWL.inverseOf, K.memilikiAset), g)
        self.assertTrue(list(g.triples((None, OWL.qualifiedCardinality, None))))
        self.assertTrue(list(g.triples((None, OWL.onDatatype, None))))
        self.assertNotIn((K.KasusKonsultasi, RDFS.subClassOf, K.PiutangDagangLancar), g)

    def test_explicit_evidence_only(self):
        data = sample()
        uri = 'urn:hikmah:case:' + 'a'*32
        facts = build_individual_facts(data, uri)
        person = URIRef(uri + ':kerabat:nenek1')
        self.assertIn((URIRef(uri), K.memilikiKerabatKandidat, person), facts)
        self.assertIn((URIRef(uri), K.jumlahNenekPenerimaLayak, Literal(1, datatype=XSD.integer)), facts)
        self.assertFalse(list(facts.triples((person, RDF.type, K.BagianNenekSeperenamKandidat))))
        self.assertFalse(list(facts.triples((URIRef(uri), K.jumlahAnak, None))))

    def test_missing_or_conflicting_data_never_distributes(self):
        for mutation in ('missing', 'dead', 'blocked', 'unverified', 'duplicate', 'unknown'):
            data = sample()
            if mutation == 'missing': del data['ahli_waris'][0]['hidup_saat_pewaris_wafat']
            if mutation == 'dead': data['ahli_waris'][0]['hidup_saat_pewaris_wafat'] = False
            if mutation == 'blocked': data['ahli_waris'][0]['penghalang_waris'] = True
            if mutation == 'unverified': data['ahli_waris'][0]['hubungan_keluarga_terverifikasi'] = False
            if mutation == 'duplicate': data['ahli_waris'].append(data['ahli_waris'][0].copy())
            if mutation == 'unknown': data['fakta_kasus']['jumlahAnak'] = None
            class Service:
                def check_connection(self): return True
                def insert_facts(self, graph): pass
                def get_relative_inferences(self, case_uri): return []
                def get_inferences(self, case_uri): return []
                def delete_case(self, case_uri): pass
            result = calculate_inheritance(data, Service())
            self.assertNotEqual(result['status'], 'SUCCESS', mutation)
            self.assertNotIn('pembagian', result)

    def test_dead_unverified_or_blocked_cannot_be_candidate(self):
        uri = 'urn:hikmah:case:' + 'c'*32
        for field in ('hidup_saat_pewaris_wafat','hubungan_keluarga_terverifikasi','penghalang_waris'):
            data = sample()
            data['ahli_waris'][0][field] = field == 'penghalang_waris'
            graph = build_individual_facts(data,uri)
            self.assertNotIn((URIRef(uri),K.memilikiKerabatKandidat,
                              URIRef(uri+':kerabat:nenek1')),graph)

    def test_complete_lineage_count_conflict(self):
        data = sample()
        data['fakta_kasus']['jumlahAnak'] = 1
        result = calculate_inheritance(data, object())
        self.assertEqual(result['status'],'INFERENCE_CONFLICT')
        self.assertNotIn('pembagian',result)

    def test_cleanup_on_query_failure(self):
        events = []
        class Service:
            def check_connection(self): return True
            def insert_facts(self, graph): events.append('insert')
            def get_relative_inferences(self, case_uri): raise RuntimeError('query failed')
            def delete_case(self, case_uri): events.append('delete')
        result = calculate_inheritance(sample(), Service())
        self.assertEqual(result['status'], 'REASONING_ERROR')
        self.assertEqual(events, ['insert', 'delete'])

    def test_inference_conflict_prevents_nominal(self):
        events = []
        class Service:
            def check_connection(self): return True
            def insert_facts(self, graph): pass
            def get_relative_inferences(self, uri):
                return [{'relative':uri+':kerabat:nenek1','class':KBR+name} for name in
                        ('BagianSaudaraSeayahPerempuanSetengah','TerhalangOlehAyah')]
            def get_inferences(self, uri): return []
            def delete_case(self, uri): events.append('deleted')
        result = calculate_inheritance(sample(),Service())
        self.assertEqual(result['status'],'INFERENCE_CONFLICT')
        self.assertNotIn('pembagian',result)
        self.assertEqual(events,['deleted'])


class FusekiTahap2(unittest.TestCase):
    """Requires docker compose up -d; skips rather than impersonating Jena."""
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        try:
            if not cls.service.check_connection():
                raise unittest.SkipTest('Fuseki unavailable')
            if not cls.service.execute_query(
                f'ASK {{ <{KBR}BagianNenekSeperenamKandidat> a <{OWL.Class}> }}')['boolean']:
                raise unittest.SkipTest('Tahap 2 ontology not mounted in Fuseki')
        except JenaError as exc:
            raise unittest.SkipTest(f'Fuseki unavailable: {exc}')

    def test_wr44_positive_negative_and_cleanup(self):
        import uuid
        for positive in (True, False):
            data = sample()
            if not positive:
                del data['fakta_kasus']['kondisiNenekSudahDiverifikasi']
            uri = 'urn:hikmah:case:' + uuid.uuid4().hex
            try:
                self.service.insert_facts(build_individual_facts(data, uri))
                rows = self.service.get_relative_inferences(uri)
                classes = {r['class'] for r in rows}
                self.assertEqual(KBR+'BagianNenekSeperenamKandidat' in classes, positive)
            finally:
                self.service.delete_case(uri)
            self.assertFalse(self.service.execute_query(
                f'ASK {{ <{uri}> <{KBR}memilikiKerabatKandidat> ?p }}')['boolean'])

    def test_isolated_consultations(self):
        import uuid
        first, second = ['urn:hikmah:case:' + uuid.uuid4().hex for _ in range(2)]
        data = sample()
        missing = sample()
        del missing['fakta_kasus']['kondisiNenekSudahDiverifikasi']
        try:
            self.service.insert_facts(build_individual_facts(data, first))
            self.service.insert_facts(build_individual_facts(missing, second))
            cls = KBR + 'BagianNenekSeperenamKandidat'
            self.assertIn(cls, {r['class'] for r in self.service.get_relative_inferences(first)})
            self.assertNotIn(cls, {r['class'] for r in self.service.get_relative_inferences(second)})
        finally:
            self.service.delete_case(first)
            self.service.delete_case(second)

    def test_wr32_sibling_positive_and_negative(self):
        import uuid
        for alive in (True, False):
            data = sample()
            data['ahli_waris'][0].update(id='s1', hubungan='saudara_seayah_perempuan',
                                         hidup_saat_pewaris_wafat=alive)
            data['fakta_kasus'] = dict(faktaSilsilahLengkap=True, ayahHidup=False,
                kakekDariAyahHidup=False, jumlahAnak=0, jumlahCucuLakiLakiGarisPutra=0,
                jumlahCucuPerempuanGarisPutra=0, jumlahSaudaraKandungLakiLaki=0,
                jumlahSaudaraKandungPerempuan=0, jumlahSaudaraSeayahLakiLaki=0,
                jumlahSaudaraSeayahPerempuan=int(alive))
            uri = 'urn:hikmah:case:' + uuid.uuid4().hex
            try:
                self.service.insert_facts(build_individual_facts(data, uri))
                inferred = {r['class'] for r in self.service.get_relative_inferences(uri)}
                self.assertEqual(KBR+'BagianSaudaraSeayahPerempuanSetengah' in inferred,alive)
            finally:
                self.service.delete_case(uri)

    def test_wr27_numeric_zero_guard_positive_negative(self):
        import uuid
        for child in (False,True):
            data = sample()
            person = data['ahli_waris'][0]
            person.update(id='seibu',hubungan='saudara_seibu_perempuan')
            if child:
                data['ahli_waris'].append(dict(person,id='putri',hubungan='anak_perempuan'))
            data['fakta_kasus'] = dict(faktaSilsilahLengkap=True,ayahHidup=False,
                kakekDariAyahHidup=False,jumlahAnak=int(child),
                jumlahCucuLakiLakiGarisPutra=0,jumlahCucuPerempuanGarisPutra=0,
                jumlahSaudaraSeibuTotal=1)
            uri = 'urn:hikmah:case:' + uuid.uuid4().hex
            try:
                self.service.insert_facts(build_individual_facts(data,uri))
                by_class = {r['class'] for r in self.service.get_relative_inferences(uri)
                            if r['relative'].endswith(':kerabat:seibu')}
                self.assertEqual(KBR+'BagianSaudaraSeibuTunggal' in by_class,not child)
            finally:
                self.service.delete_case(uri)

    def test_wr46_47_48_are_markers_not_distributions(self):
        data = sample()
        data['ahli_waris'][0].update(id='pengganti1',hubungan='ahli_waris_pengganti_khi')
        data['fakta_kasus'] = {'adaHartaBersama':True,'adaWasiatTerverifikasi':True}
        result = calculate_inheritance(data,self.service)
        self.assertEqual(result['status'],'NEEDS_EXPERT_REVIEW')
        self.assertNotIn('pembagian',result)
        self.assertNotIn('nominal',result)
        for marker in ('KasusWarisAdaKondisiHartaBersama','KasusWarisAdaWasiat',
                       'KasusWarisMembutuhkanKebijakanPengganti'):
            self.assertIn(marker,result['penanda_kasus'])

    def test_wr36_38_forward_chain_never_final(self):
        import uuid
        for daughter in (True, False):
            data = sample()
            sister = dict(data['ahli_waris'][0],id='kandung',hubungan='saudara_kandung_perempuan')
            half = dict(sister,id='seayah',hubungan='saudara_seayah_perempuan')
            data['ahli_waris'] = [sister,half]
            if daughter:
                data['ahli_waris'].append(dict(sister,id='putri',hubungan='anak_perempuan'))
            data['fakta_kasus'] = dict(faktaSilsilahLengkap=True,ayahHidup=False,
                kakekDariAyahHidup=False,jumlahAnakPerempuan=int(daughter),
                jumlahAnakLakiLaki=0,jumlahCucuLakiLakiGarisPutra=0,
                jumlahSaudaraKandungLakiLaki=0,jumlahSaudaraKandungPerempuan=1,
                jumlahSaudaraSeayahPerempuan=1)
            uri = 'urn:hikmah:case:' + uuid.uuid4().hex
            try:
                self.service.insert_facts(build_individual_facts(data,uri))
                by_id = {}
                for row in self.service.get_relative_inferences(uri):
                    by_id.setdefault(row['relative'].rsplit(':',1)[-1],set()).add(row['class'])
                self.assertEqual(KBR+'SaudaraKandungPerempuanAshabahMaalGhair' in
                                 by_id.get('kandung',set()),daughter)
                self.assertEqual(KBR+'TerhalangOlehSaudaraKandungPerempuanAshabah' in
                                 by_id.get('seayah',set()),daughter)
            finally:
                self.service.delete_case(uri)


if __name__ == '__main__':
    unittest.main()
