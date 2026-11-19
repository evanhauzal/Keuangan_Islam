"""Unit matematika/validasi dan integrasi Fuseki nyata."""
import copy
from fractions import Fraction
import unittest
import uuid

from rdflib import RDF, URIRef
from engine.jena_service import JenaError, JenaService, KBR
from engine.warisan import (WarisanError, adjust_aul, build_rdf_facts, calculate_fixed_shares,
    calculate_inheritance, calculate_net_estate, calculate_nominal_distribution,
    resolve_inferred_shares, validate_input, validate_scope)


def fixture():
    return {'jenis_kelamin_pewaris': 'laki_laki',
            'aset': [{'nama': 'Rumah', 'jenis': 'barang', 'nilai_rupiah': 300000000}],
            'utang': [{'nama': 'Utang', 'nominal': 15000000}], 'biaya_jenazah': 5000000,
            'kewajiban_lain_terverifikasi': 0, 'aset_milik_pewaris_terverifikasi': True,
            'keluarga': {'jumlah_istri': 1, 'jumlah_suami': 0, 'jumlah_anak_laki_laki': 2,
                        'jumlah_anak_perempuan': 1, 'ayah_hidup': False, 'ibu_hidup': False,
                        'jumlah_saudara_kandung': 2, 'jumlah_saudara_seayah': 0,
                        'jumlah_saudara_seibu': 0},
            'ada_ahli_waris_lain': False, 'ada_sengketa_atau_kondisi_khusus': False}


class UnitWarisan(unittest.TestCase):
    def test_fraction_and_fixed(self):
        self.assertEqual(calculate_fixed_shares([{'bagian': Fraction(1, 8)}, {'bagian': Fraction(1, 6)}]), Fraction(7, 24))

    def test_aul_math(self):
        self.assertEqual(adjust_aul([Fraction(1, 4), Fraction(1, 6), Fraction(1, 6), Fraction(2, 3)]), [Fraction(3, 15), Fraction(2, 15), Fraction(2, 15), Fraction(8, 15)])

    def test_rounding(self):
        shares = [{'ahli_waris': 'Anak', 'jumlah': 3, 'bagian': Fraction(1), 'aturan': 'WR07'}]
        actual = calculate_nominal_distribution(10, shares)
        self.assertEqual(actual[0]['nominal_individual'], [4, 3, 3])
        self.assertEqual(actual[0]['penyesuaian_pembulatan'], [1, 0, 0])
        self.assertEqual(actual[0]['nominal_total'], 10)

    def test_net_multiple(self):
        d = fixture(); d['aset'].append({'nama': 'Tabungan', 'jenis': 'uang', 'nilai_rupiah': 3}); d['utang'].append({'nama': 'Lain', 'nominal': 2})
        self.assertEqual(calculate_net_estate(d)['harta_bersih'], 280000001)

    def test_invalid_numbers(self):
        for field, value in [('nilai_rupiah', -1), ('nilai_rupiah', 1.0), ('nilai_rupiah', float('nan'))]:
            with self.subTest(value=value):
                d = fixture(); d['aset'][0][field] = value
                self.assertEqual(calculate_inheritance(d)['status'], 'INVALID_INPUT')
        d = fixture(); d['utang'][0]['nominal'] = -1
        self.assertEqual(calculate_inheritance(d)['status'], 'INVALID_INPUT')
        for value in (-1, 1.5, True):
            d = fixture(); d['keluarga']['jumlah_anak_laki_laki'] = value
            self.assertEqual(calculate_inheritance(d)['status'], 'INVALID_INPUT')

    def test_missing_not_zero(self):
        for value in (None,):
            d = fixture(); d['keluarga']['jumlah_anak_laki_laki'] = value
            self.assertEqual(calculate_inheritance(d)['status'], 'INCOMPLETE_DATA')
        d = fixture(); del d['keluarga']['ibu_hidup']
        self.assertEqual(calculate_inheritance(d)['status'], 'INCOMPLETE_DATA')
        for field in ('jumlah_saudara_seayah', 'jumlah_saudara_seibu'):
            d = fixture(); del d['keluarga'][field]
            self.assertEqual(calculate_inheritance(d)['status'], 'INCOMPLETE_DATA')
            d = fixture(); d['keluarga'][field] = None
            self.assertEqual(calculate_inheritance(d)['status'], 'INCOMPLETE_DATA')

    def test_nonzero_jenis_saudara_yang_belum_dimodelkan(self):
        for field in ('jumlah_saudara_seayah', 'jumlah_saudara_seibu'):
            d = fixture(); d['keluarga'][field] = 1
            r = calculate_inheritance(d)
            self.assertEqual(r['status'], 'OUT_OF_SCOPE')
            self.assertNotIn('pembagian', r)

    def test_ownership_confirmation(self):
        d = fixture(); del d['aset_milik_pewaris_terverifikasi']
        self.assertEqual(calculate_inheritance(d)['status'], 'INCOMPLETE_DATA')
        d = fixture(); d['aset_milik_pewaris_terverifikasi'] = False
        self.assertEqual(calculate_inheritance(d)['status'], 'INCOMPLETE_DATA')

    def test_duplicates_and_spouse(self):
        d = fixture(); d['aset'].append(copy.deepcopy(d['aset'][0]))
        self.assertEqual(calculate_inheritance(d)['status'], 'INVALID_INPUT')
        d = fixture(); d['utang'].append(copy.deepcopy(d['utang'][0]))
        self.assertEqual(calculate_inheritance(d)['status'], 'INVALID_INPUT')
        d = fixture(); d['keluarga']['jumlah_suami'] = 1
        self.assertEqual(calculate_inheritance(d)['status'], 'INVALID_INPUT')
        d = fixture(); d['keluarga']['jumlah_istri'] = 5
        self.assertEqual(calculate_inheritance(d)['status'], 'INVALID_INPUT')

    def test_exhausted_and_insolvent(self):
        d = fixture(); d['utang'][0]['nominal'] = 295000000
        r = calculate_inheritance(d); self.assertEqual(r['status'], 'NO_DISTRIBUTABLE_ESTATE'); self.assertEqual(r['kewajiban_belum_terlunasi'], 0)
        d['utang'][0]['nominal'] += 1
        r = calculate_inheritance(d); self.assertEqual(r['status'], 'NO_DISTRIBUTABLE_ESTATE'); self.assertEqual(r['kewajiban_belum_terlunasi'], 1)

    def test_out_of_scope(self):
        for change in ('other', 'radd', 'father', 'siblings', 'none', 'special'):
            with self.subTest(change=change):
                d = fixture()
                if change == 'other': d['ada_ahli_waris_lain'] = True
                elif change == 'special': d['ada_sengketa_atau_kondisi_khusus'] = True
                else:
                    d['keluarga'].update(jumlah_anak_laki_laki=0, jumlah_saudara_kandung=0)
                    if change == 'radd': d['keluarga']['jumlah_anak_perempuan'] = 1
                    if change == 'father': d['keluarga']['ayah_hidup'] = True
                    if change == 'siblings': d['keluarga']['jumlah_saudara_kandung'] = 1
                    if change == 'none': d['keluarga'].update(jumlah_istri=0, jumlah_anak_perempuan=0)
                self.assertEqual(calculate_inheritance(d)['status'], 'OUT_OF_SCOPE')

    def test_missing_and_conflicting_inference(self):
        with self.assertRaises(WarisanError) as missing:
            resolve_inferred_shares([], fixture())
        self.assertEqual(missing.exception.status, 'INSUFFICIENT_KNOWLEDGE')
        with self.assertRaises(WarisanError) as conflict:
            resolve_inferred_shares([{'class': KBR + 'BagianSuamiSetengah'}], fixture())
        self.assertEqual(conflict.exception.status, 'INFERENCE_CONFLICT')

    def test_no_fallback_when_unreachable(self):
        r = calculate_inheritance(fixture(), JenaService('http://127.0.0.1:1/hikmah'))
        self.assertEqual(r['status'], 'CONNECTION_ERROR')
        self.assertNotIn('pembagian', r)

    def test_no_fallback_when_inference_missing(self):
        class Missing:
            cleaned = False
            def check_connection(self): return True
            def insert_facts(self, graph): pass
            def get_inferences(self, case): return []
            def delete_case(self, case): self.cleaned = True
        service = Missing()
        result = calculate_inheritance(fixture(), service)
        self.assertEqual(result['status'], 'INSUFFICIENT_KNOWLEDGE')
        self.assertTrue(service.cleaned)
        self.assertNotIn('pembagian', result)

    def test_rdf_validation_aggregation_and_scope(self):
        d = fixture(); uri = 'urn:hikmah:case:' + uuid.uuid4().hex
        graph = build_rdf_facts(d, uri)
        self.assertIn((URIRef(uri), RDF.type, URIRef(KBR+'KasusWarisDalamCakupan')), graph)
        self.assertEqual(int(graph.value(URIRef(uri), URIRef(KBR+'jumlahAnak'))), 3)
        d['ada_ahli_waris_lain'] = True
        with self.assertRaises(WarisanError): build_rdf_facts(d, uri)


class IntegrationWarisan(unittest.TestCase):
    def test_w01(self):
        r = calculate_inheritance(fixture())
        self.assertEqual(r['status'], 'SUCCESS', r)
        self.assertEqual(r['aturan_aktif'], ['WR01', 'WR07', 'WR08'])
        groups = {x['ahli_waris']: x for x in r['pembagian']}
        self.assertEqual(groups['Istri']['nominal_individual'], [35000000])
        self.assertEqual(groups['Anak laki-laki']['nominal_individual'], [98000000, 98000000])
        self.assertEqual(groups['Anak perempuan']['nominal_individual'], [49000000])
        self.assertEqual(r['ahli_waris_terhalang'][0]['aturan'], 'WR08')
        self.assertTrue(any(x.get('code') == 'WR08' and x.get('teksArab') and x.get('terjemahan') for x in r['inferensi']))
        self.assertTrue(r['valid'])

    def test_w02(self):
        d = fixture(); d['jenis_kelamin_pewaris'] = 'perempuan'; d['aset'][0]['nilai_rupiah'] = 140000000
        d['keluarga'].update(jumlah_istri=0, jumlah_suami=1, jumlah_anak_laki_laki=1, jumlah_anak_perempuan=0, ayah_hidup=True, ibu_hidup=True, jumlah_saudara_kandung=0)
        r = calculate_inheritance(d); self.assertEqual(r['status'], 'SUCCESS', r)
        self.assertEqual({g['ahli_waris']:g['nominal_total'] for g in r['pembagian']}, {'Suami':30000000, 'Ayah':20000000, 'Ibu':20000000, 'Anak laki-laki':50000000})

    def test_w03(self):
        d = fixture(); d['aset'][0]['nilai_rupiah'] = 260000000
        d['keluarga'].update(jumlah_istri=2, jumlah_anak_laki_laki=1, jumlah_anak_perempuan=0, jumlah_saudara_kandung=0)
        r = calculate_inheritance(d); self.assertEqual(r['status'], 'SUCCESS', r)
        g = {x['ahli_waris']: x for x in r['pembagian']}
        self.assertEqual(g['Istri']['nominal_individual'], [15000000,15000000]); self.assertEqual(g['Anak laki-laki']['nominal_total'],210000000)

    def test_w04(self):
        d = fixture(); d['keluarga'].update(jumlah_istri=0, jumlah_anak_laki_laki=1, jumlah_anak_perempuan=0, jumlah_saudara_kandung=0)
        r = calculate_inheritance(d); self.assertEqual(r['status'], 'SUCCESS', r)
        self.assertEqual(r['pembagian'][0]['nominal_total'], 280000000)

    def test_w05(self):
        d = fixture(); d['aset'][0]['nilai_rupiah']=110000000
        d['keluarga'].update(jumlah_istri=0, jumlah_anak_laki_laki=1, jumlah_anak_perempuan=1, jumlah_saudara_kandung=0)
        r = calculate_inheritance(d); self.assertEqual(r['status'], 'SUCCESS', r)
        self.assertEqual({g['ahli_waris']:g['nominal_total'] for g in r['pembagian']}, {'Anak laki-laki':60000000,'Anak perempuan':30000000})

    def test_cleanup_success_and_failure(self):
        service = JenaService()
        result = calculate_inheritance(fixture(), service)
        self.assertEqual(result['status'], 'SUCCESS', result)
        uri = URIRef(result['case_uri']).n3()
        self.assertFalse(service.execute_query(f'ASK {{ {uri} ?p ?o }}')['boolean'])
        class FailAfterInsert(JenaService):
            def insert_facts(self, graph):
                self.case = next(str(s) for s in graph.subjects(RDF.type, URIRef(KBR+'KasusWarisDalamCakupan')))
                super().insert_facts(graph)
            def get_inferences(self, case_uri):
                raise JenaError('forced test error')
        failing = FailAfterInsert()
        self.assertEqual(calculate_inheritance(fixture(), failing)['status'], 'REASONING_ERROR')
        self.assertFalse(service.execute_query(f'ASK {{ {URIRef(failing.case).n3()} ?p ?o }}')['boolean'])

    def test_case_isolation(self):
        service = JenaService(); a='urn:hikmah:case:'+uuid.uuid4().hex; b='urn:hikmah:case:'+uuid.uuid4().hex
        da=fixture(); db=fixture(); db['keluarga'].update(jumlah_istri=0, jumlah_saudara_kandung=0)
        try:
            service.insert_facts(build_rdf_facts(da,a)); service.insert_facts(build_rdf_facts(db,b))
            codes_a={x.get('code') for x in service.get_inferences(a)}; codes_b={x.get('code') for x in service.get_inferences(b)}
            self.assertIn('WR08',codes_a); self.assertNotIn('WR08',codes_b); self.assertNotIn('WR01',codes_b)
        finally:
            service.delete_case(a); service.delete_case(b)

    def test_input_literal_escaping(self):
        d = fixture(); d['aset'][0]['nama'] = 'Rumah "uji"\n} ; DROP ALL ; #'
        result = calculate_inheritance(d)
        self.assertEqual(result['status'], 'SUCCESS', result)
        self.assertEqual(result['total_distribusi'], 280000000)


class IntegrationLanjutan(unittest.TestCase):
    """Mode opt-in menjaga kontrak OUT_OF_SCOPE pada suite lama."""
    def case(self, number):
        d = fixture(); d['aset'][0]['nilai_rupiah'] = 170000000 if number == 7 else 140000000
        f = d['keluarga']
        f.update(jumlah_istri=0, jumlah_suami=0, jumlah_anak_laki_laki=0,
                 jumlah_anak_perempuan=0, ayah_hidup=False, ibu_hidup=False, jumlah_saudara_kandung=0)
        if number == 1: f.update(ayah_hidup=True, ibu_hidup=True)
        if number == 2: d['jenis_kelamin_pewaris']='perempuan'; f.update(ayah_hidup=True, ibu_hidup=True, jumlah_suami=1)
        if number == 3: f.update(ayah_hidup=True, ibu_hidup=True, jumlah_istri=1)
        if number == 4: f.update(ayah_hidup=True, jumlah_anak_perempuan=1)
        if number == 5: f.update(jumlah_istri=1, jumlah_anak_perempuan=1)
        if number == 6: f.update(jumlah_anak_perempuan=2)
        if number == 7: d['jenis_kelamin_pewaris']='perempuan'; f.update(ayah_hidup=True, ibu_hidup=True, jumlah_suami=1, jumlah_anak_perempuan=2)
        if number == 8: f.update(ibu_hidup=True, jumlah_anak_perempuan=1)
        return d

    def assert_case(self, number, expected, method, codes):
        r = calculate_inheritance(self.case(number), extended=True)
        self.assertEqual(r['status'], 'SUCCESS', r)
        self.assertEqual({g['ahli_waris']:g['nominal_total'] for g in r['pembagian']}, expected)
        self.assertEqual(r['metode_pembagian'], method)
        self.assertTrue(set(codes).issubset(r['aturan_aktif']), r['aturan_aktif'])
        self.assertTrue(r['valid']); self.assertEqual(r['sisa_harta'], 0)
        self.assertTrue(all(row.get('kodeAyat') and row.get('teksArab') and row.get('terjemahan') for row in r['inferensi']))
        return r

    def test_F01(self): self.assert_case(1, {'Ibu':40000000,'Ayah':80000000}, 'furudh_ashabah', ['WR11','WR12'])
    def test_F02(self): self.assert_case(2, {'Suami':60000000,'Ibu':20000000,'Ayah':40000000}, 'furudh_ashabah', ['WR04','WR12','WR16'])
    def test_F03(self): self.assert_case(3, {'Istri':30000000,'Ibu':30000000,'Ayah':60000000}, 'furudh_ashabah', ['WR02','WR12','WR16'])
    def test_F04(self): self.assert_case(4, {'Anak perempuan':60000000,'Ayah':60000000}, 'furudh_ashabah', ['WR06','WR09','WR12'])
    def test_F05(self): self.assert_case(5, {'Istri':15000000,'Anak perempuan':105000000}, 'radd', ['WR01','WR09','WR15','WR17'])
    def test_F06(self):
        r = self.assert_case(6, {'Anak perempuan':120000000}, 'radd', ['WR10','WR15','WR17'])
        self.assertEqual(r['pembagian'][0]['nominal_individual'], [60000000,60000000])
    def test_F07(self):
        r = self.assert_case(7, {'Suami':30000000,'Ayah':20000000,'Ibu':20000000,'Anak perempuan':80000000}, 'aul', ['WR03','WR05','WR06','WR10','WR12','WR14'])
        girls = next(g for g in r['pembagian'] if g['ahli_waris'] == 'Anak perempuan')
        self.assertEqual(girls['nominal_individual'], [40000000,40000000])
    def test_F08(self): self.assert_case(8, {'Ibu':30000000,'Anak perempuan':90000000}, 'radd', ['WR05','WR09','WR15','WR17'])

    def test_legacy_opt_in(self):
        d = self.case(5)
        self.assertEqual(calculate_inheritance(d)['status'], 'OUT_OF_SCOPE')
        self.assertEqual(calculate_inheritance(d, extended=True)['status'], 'SUCCESS')

    def test_missing_siblings_and_out_of_scope(self):
        for field in ('jumlah_saudara_kandung', 'jumlah_saudara_seayah', 'jumlah_saudara_seibu'):
            d = self.case(5); d['keluarga'][field] = None
            self.assertEqual(calculate_inheritance(d, extended=True)['status'], 'INCOMPLETE_DATA')
            d['keluarga'][field] = 1
            self.assertEqual(calculate_inheritance(d, extended=True)['status'], 'OUT_OF_SCOPE')
        d = self.case(5); d['keluarga']['jumlah_anak_perempuan']=0; d['keluarga']['ibu_hidup']=True; d['keluarga']['jumlah_istri']=0
        self.assertEqual(calculate_inheritance(d, extended=True)['status'], 'OUT_OF_SCOPE')

    def test_wr11a_and_wr13_rule_positives(self):
        from rdflib import Graph, Literal, Namespace, XSD
        k = Namespace(KBR); service = JenaService()
        for mother_only in (True, False):
            uri = 'urn:hikmah:case:' + uuid.uuid4().hex; x=URIRef(uri); graph=Graph()
            graph.add((x,RDF.type,k.KasusWarisDalamCakupan))
            for p,v in [(k.faktaKeluargaLengkap,True),(k.ayahHidup,not mother_only),(k.ibuHidup,mother_only)]: graph.add((x,p,Literal(v,datatype=XSD.boolean)))
            for p,v in [(k.jumlahAnak,0),(k.jumlahSaudaraRelevanIbu,0),(k.jumlahSaudaraKandung,0 if mother_only else 1)]: graph.add((x,p,Literal(v,datatype=XSD.nonNegativeInteger)))
            try:
                service.insert_facts(graph); rows=service.get_inferences(uri)
                target='BagianIbuSepertiga' if mother_only else 'SaudaraKandungTerhalangOlehAyah'
                self.assertIn(KBR+target,{r.get('class') for r in rows})
            finally: service.delete_case(uri)

    def test_snapshot_changed_and_cleanup(self):
        from rdflib import URIRef
        class ChangeDuringStage(JenaService):
            def insert_facts(self, graph):
                super().insert_facts(graph)
                prop=URIRef(KBR+'bagianTetapSelesai')
                for case in graph.subjects(prop,None):
                    self.case=str(case)
                    self.execute_update(f'PREFIX k: <{KBR}> DELETE {{ {case.n3()} k:jumlahIstri ?v }} INSERT {{ {case.n3()} k:jumlahIstri 2 }} WHERE {{ {case.n3()} k:jumlahIstri ?v }}')
        s=ChangeDuringStage(); r=calculate_inheritance(self.case(5),s,extended=True)
        self.assertEqual(r['status'],'INFERENCE_CONFLICT',r)
        self.assertFalse(s.execute_query(f'ASK {{ {URIRef(s.case).n3()} ?p ?o }}')['boolean'])

    def test_inferred_class_retracted_between_stages(self):
        class RemoveScope(JenaService):
            def insert_facts(self, graph):
                super().insert_facts(graph)
                for case in graph.subjects(URIRef(KBR+'bagianTetapSelesai'),None):
                    self.case=str(case)
                    self.execute_update(f'DELETE DATA {{ {case.n3()} a <{KBR}KasusWarisDalamCakupan> }}')
        s=RemoveScope(); r=calculate_inheritance(self.case(5),s,extended=True)
        self.assertEqual(r['status'],'INFERENCE_CONFLICT',r)
        self.assertFalse(s.execute_query(f'ASK {{ {URIRef(s.case).n3()} ?p ?o }}')['boolean'])

    def test_conflicting_adjustments_and_cleanup(self):
        class Conflict(JenaService):
            def insert_facts(self, graph):
                super().insert_facts(graph)
                for s in graph.subjects(RDF.type, URIRef(KBR+'KasusWarisDalamCakupan')): self.case=str(s)
            def get_inferences(self, case_uri):
                rows=super().get_inferences(case_uri)
                if any(r.get('class') == KBR+'RaddLayak' for r in rows):
                    rows.append({'class':KBR+'AulLayak','code':'WR14','kodeAyat':'4:11'})
                return rows
        s=Conflict(); r=calculate_inheritance(self.case(5),s,extended=True)
        self.assertEqual(r['status'],'INFERENCE_CONFLICT',r)
        self.assertFalse(s.execute_query(f'ASK {{ {URIRef(s.case).n3()} ?p ?o }}')['boolean'])

    def test_missing_radd_recipient_rejected(self):
        class MissingRecipient(JenaService):
            def get_inferences(self, case_uri):
                return [r for r in super().get_inferences(case_uri) if r.get('class') != KBR+'PenerimaRaddIbu']
        r=calculate_inheritance(self.case(8),MissingRecipient(),extended=True)
        self.assertEqual(r['status'],'INSUFFICIENT_KNOWLEDGE',r)
        self.assertNotIn('pembagian',r)

    def test_adjustment_threshold_and_father_ashabah(self):
        from rdflib import Graph, Literal, Namespace, XSD
        k = Namespace(KBR); service = JenaService()
        for number, numerator, denominator in [(5,1,1),(4,2,3),(5,0,1)]:
            d=self.case(number); uri='urn:hikmah:case:'+uuid.uuid4().hex
            initial=build_rdf_facts(d,uri,extended=True); case=URIRef(uri); second=Graph()
            for p,v in [(k.pembilangBagianTetap,numerator),(k.penyebutBagianTetap,denominator)]:
                second.add((case,p,Literal(v,datatype=XSD.nonNegativeInteger)))
            second.add((case,k.bagianTetapSelesai,Literal(True,datatype=XSD.boolean)))
            try:
                service.insert_facts(initial); service.insert_facts(second)
                classes={r.get('class') for r in service.get_inferences(uri)}
                self.assertNotIn(KBR+'AulLayak',classes)
                self.assertNotIn(KBR+'RaddLayak',classes)
                if number == 4: self.assertIn(KBR+'AyahPenerimaSisa',classes)
            finally: service.delete_case(uri)

    def test_advanced_case_isolation(self):
        from rdflib import Graph, Literal, Namespace, XSD
        k=Namespace(KBR); s=JenaService()
        a='urn:hikmah:case:'+uuid.uuid4().hex; b='urn:hikmah:case:'+uuid.uuid4().hex
        try:
            s.insert_facts(build_rdf_facts(self.case(5),a,extended=True))
            s.insert_facts(build_rdf_facts(self.case(4),b,extended=True))
            for uri,p,q in [(a,5,8),(b,2,3)]:
                g=Graph(); x=URIRef(uri)
                for pred,val in [(k.pembilangBagianTetap,p),(k.penyebutBagianTetap,q)]: g.add((x,pred,Literal(val,datatype=XSD.nonNegativeInteger)))
                g.add((x,k.bagianTetapSelesai,Literal(True,datatype=XSD.boolean)))
                s.insert_facts(g)
            ca={r.get('class') for r in s.get_inferences(a)}; cb={r.get('class') for r in s.get_inferences(b)}
            self.assertIn(KBR+'RaddLayak',ca); self.assertNotIn(KBR+'RaddLayak',cb)
            self.assertIn(KBR+'AyahPenerimaSisa',cb); self.assertNotIn(KBR+'AyahPenerimaSisa',ca)
        finally: s.delete_case(a); s.delete_case(b)

    def test_advanced_hijab_and_rounding(self):
        d=fixture(); d['keluarga']['ayah_hidup']=True
        r=calculate_inheritance(d,extended=True); self.assertEqual(r['status'],'SUCCESS',r)
        self.assertEqual(r['ahli_waris_terhalang'][0]['aturan_penghalang'], ['WR08','WR13'])
        d=self.case(5); d['aset'][0]['nilai_rupiah']=20000001
        r=calculate_inheritance(d,extended=True); self.assertEqual(r['status'],'SUCCESS',r)
        self.assertEqual(r['harta_bersih'],1); self.assertEqual(r['total_distribusi'],1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
