"""Unit dan integrasi zakat melalui Fuseki nyata."""
import copy
from datetime import date, timedelta
from decimal import Decimal
import unittest

from engine.jena_service import JenaError, JenaService, KBR
from engine.zakat import (ZakatError, build_zakat_rdf, classify_assets, calculate_haul, calculate_nisab, calculate_zakat_mal,
                           calculate_zakat_perdagangan, deductible_debts, hijri_anniversary,
                           validate_mal_history_ownership)


def history(amount, unit='rupiah'):
    start=date(2025,11,1); end=date(2026,11,19)
    return {'jenis_bukti':'minimum_harian_terverifikasi','unit':unit,
            'catatan':[{'tanggal':(start+timedelta(days=i)).isoformat(),'minimum_basis':amount,
                        'maksimum_harga_emas':1500000} for i in range((end-start).days+1)]}


def base(kind='zakat_mal'):
    d={'jenis_konsultasi':kind,'harga_emas_per_gram':1500000,'sumber_harga_emas':'harga ilustrasi',
       'tanggal_harga_emas':'2026-11-19','tanggal_perhitungan':'2026-11-19'}
    if kind=='zakat_mal':
        d['aset']=[{'id':'A1','nama':'Simpanan','jenis':'uang','tujuan':'simpanan',
                    'nilai_rupiah':170000000,'tanggal_mulai_milik':'2025-01-01','kepemilikan_penuh':True}]
        d['riwayat']=history(170000000)
    else:
        d['nama_usaha']='Toko'; d['tanggal_mulai_usaha']='2025-01-01'
        d['aset']=[{'id':'B1','nama':'Kas','jenis':'uang','tujuan':'kas_usaha','nilai_rupiah':100000000,'kepemilikan_penuh':True},
                   {'id':'B2','nama':'Stok','jenis':'barang','tujuan':'dijual_kembali','nilai_rupiah':150000000,'kepemilikan_penuh':True},
                   {'id':'B3','nama':'Piutang','jenis':'piutang','tujuan':'piutang_lancar','nilai_rupiah':50000000,'kepemilikan_penuh':True},
                   {'id':'B4','nama':'Toko','jenis':'barang','tujuan':'operasional','nilai_rupiah':500000000,'kepemilikan_penuh':True}]
        d['utang']=[{'id':'U1','nama':'Utang pemasok','nominal':40000000,'tanggal_jatuh_tempo':'2027-01-01','angsuran':[]},
                    {'id':'U2','nama':'Jangka panjang','nominal':100000000,'tanggal_jatuh_tempo':'2029-01-01','angsuran':[]}]
        d['riwayat']=history(260000000)
    return d


class UnitZakat(unittest.TestCase):
    def test_nisab_exact(self):
        self.assertEqual(calculate_nisab(1500000),Decimal(127500000))
        for v in (0,-1,1.5,True,'NaN','Infinity'):
            with self.subTest(value=v), self.assertRaises(ZakatError): calculate_nisab(v)

    def test_hijri_boundary(self):
        start=date(2025,1,1); anniversary=hijri_anniversary(start)
        self.assertLess((anniversary-start).days,365)
        self.assertEqual(anniversary,date(2025,12,21))

    def test_history_insufficient_and_gap(self):
        h=history(170000000); h['catatan']=h['catatan'][-2:]
        with self.assertRaises(ZakatError) as ctx: calculate_haul(h,date(2026,11,19),Decimal(170000000),Decimal(1500000))
        self.assertEqual(ctx.exception.status,'INCOMPLETE_DATA')
        h=history(170000000); del h['catatan'][10]
        with self.assertRaises(ZakatError) as ctx: calculate_haul(h,date(2026,11,19),Decimal(170000000),Decimal(1500000))
        self.assertEqual(ctx.exception.status,'INCOMPLETE_DATA')

    def test_history_fall_resets_haul(self):
        h=history(170000000); h['catatan'][-2]['minimum_basis']=100000000
        self.assertFalse(calculate_haul(h,date(2026,11,19),Decimal(170000000),Decimal(1500000))['terpenuhi'])

    def test_exact_haul_anniversary(self):
        start=date(2025,1,1); end=hijri_anniversary(start)
        h={'jenis_bukti':'minimum_harian_terverifikasi','unit':'rupiah',
           'catatan':[{'tanggal':(start+timedelta(days=i)).isoformat(),'minimum_basis':170000000,'maksimum_harga_emas':1500000} for i in range((end-start).days+1)]}
        self.assertTrue(calculate_haul(h,end,Decimal(170000000),Decimal(1500000))['terpenuhi'])
        h['catatan'].pop()
        with self.assertRaises(ZakatError) as ctx:
            calculate_haul(h,end-timedelta(days=1),Decimal(170000000),Decimal(1500000))
        self.assertEqual(ctx.exception.status,'INCOMPLETE_DATA')

    def test_debts_and_installments(self):
        d=base('zakat_perdagangan')
        d['utang'][1]['angsuran']=[{'nominal':10000000,'tanggal_jatuh_tempo':'2027-01-01'},
                                  {'nominal':90000000,'tanggal_jatuh_tempo':'2029-01-01'}]
        d['utang'][1]['jadwal_lengkap']=True
        details=deductible_debts(d)
        self.assertEqual([x['pengurang'] for x in details],[40000000,10000000])

    def test_ownership_boundary_without_jena(self):
        d=base(); decisions=[{'kelompok':'uang'}]
        validate_mal_history_ownership(d, decisions, d['riwayat'])
        d['aset'][0]['tanggal_mulai_milik']='2026-01-01'
        with self.assertRaises(ZakatError) as ctx:
            validate_mal_history_ownership(d, decisions, d['riwayat'])
        self.assertEqual(ctx.exception.status,'INCOMPLETE_DATA')
        # A personal-use good is excluded from the zakat basis and cannot
        # invalidate the earlier savings account's history.
        d['aset'][0]['tanggal_mulai_milik']='2025-01-01'
        d['aset'].append({'id':'P1','tanggal_mulai_milik':'2026-01-01'})
        validate_mal_history_ownership(d, decisions+[{'kelompok':'pribadi'}], d['riwayat'])


class IntegrationZakat(unittest.TestCase):
    def test_ZM01(self):
        r=calculate_zakat_mal(base()); self.assertEqual(r['status'],'SUCCESS',r)
        self.assertEqual((r['nisab_rupiah'],r['nominal_zakat'],r['status_kewajiban']),(127500000,4250000,'WAJIB_DALAM_CAKUPAN'))
        self.assertEqual(r['aturan_aktif'],['AS01','ZK01'])
        self.assertTrue(r['inferensi_kewajiban'][0]['teksArab'])

    def test_ZM02_gold(self):
        d=base(); d['aset']=[{'id':'E1','nama':'Emas','jenis':'emas','tujuan':'simpanan','berat_emas_gram':100,'kadar_emas':1,'tanggal_mulai_milik':'2025-01-01','kepemilikan_penuh':True}]
        d['riwayat']=history(100,'gram_emas_murni'); r=calculate_zakat_mal(d)
        self.assertEqual(r['status'],'SUCCESS',r); self.assertEqual(r['zakat_emas_gram'],'2.5'); self.assertEqual(r['nominal_zakat'],3750000)
        self.assertIn('AS02',r['aturan_aktif'])

    def test_ZM03_boundary(self):
        d=base(); d['aset'][0]['nilai_rupiah']=127500000; d['riwayat']=history(127500000)
        r=calculate_zakat_mal(d); self.assertEqual(r['status'],'SUCCESS',r); self.assertTrue(r['nisab_terpenuhi']); self.assertIn('ZK01',r['aturan_aktif'])

    def test_ZM04_below(self):
        d=base(); d['aset'][0]['nilai_rupiah']=127499999; d['riwayat']=history(127499999)
        r=calculate_zakat_mal(d); self.assertEqual(r['status'],'SUCCESS',r); self.assertFalse(r['nisab_terpenuhi']); self.assertNotIn('ZK01',r['aturan_aktif']); self.assertIsNone(r['nominal_zakat'])

    def test_ZM05_exclusion(self):
        d=base()
        for i,n in enumerate(('Rumah','Mobil')):
            d['aset'].append({'id':'P'+str(i),'nama':n,'jenis':'barang','tujuan':'pribadi','nilai_rupiah':100000000,'kepemilikan_penuh':True})
        r=calculate_zakat_mal(d); self.assertEqual(r['status'],'SUCCESS',r)
        self.assertEqual(r['basis_zakat'],170000000); self.assertEqual([x['aturan'] for x in r['aset']].count('AS06'),2)

    def test_ZM06_missing_history(self):
        d=base(); del d['riwayat']; self.assertEqual(calculate_zakat_mal(d)['status'],'INCOMPLETE_DATA')

    def test_ZM07_unknown_ownership(self):
        d=base(); d['aset'][0]['kepemilikan_penuh']=None; self.assertEqual(calculate_zakat_mal(d)['status'],'INCOMPLETE_DATA')

    def test_ZM08_mixed_group(self):
        d=base(); d['aset'].append({'id':'E','nama':'Emas','jenis':'emas','tujuan':'simpanan','berat_emas_gram':30,'kadar_emas':1,'tanggal_mulai_milik':'2025-01-01','kepemilikan_penuh':True})
        self.assertEqual(calculate_zakat_mal(d)['status'],'OUT_OF_SCOPE')

    def test_history_cannot_predate_ownership_of_contributing_asset(self):
        for kind, changes in (
            ('uang', {'tanggal_mulai_milik': '2026-01-01'}),
            ('emas', {'tanggal_mulai_milik': '2026-01-01'}),
        ):
            with self.subTest(kind=kind):
                d=base()
                if kind == 'emas':
                    d['aset']=[{'id':'E1','nama':'Emas simpanan','jenis':'emas',
                                'tujuan':'simpanan','berat_emas_gram':100,'kadar_emas':1,
                                'tanggal_mulai_milik':'2026-01-01','kepemilikan_penuh':True}]
                    d['riwayat']=history(100,'gram_emas_murni')
                else:
                    d['aset'][0].update(changes)
                r=calculate_zakat_mal(d)
                self.assertEqual(r['status'],'INCOMPLETE_DATA',r)
                self.assertNotIn('nominal_zakat',r)
                self.assertIn('setelah awal riwayat gabungan',r['reasons'][0])

    def test_late_separate_asset_requires_attributable_evidence_not_haul_reset(self):
        d=base()
        d['aset'].append({'id':'A2','nama':'Tabungan baru','jenis':'uang',
                          'tujuan':'simpanan','nilai_rupiah':20000000,
                          'tanggal_mulai_milik':'2026-10-01','kepemilikan_penuh':True})
        # Earlier savings alone may have met nisab; we cannot attribute the
        # combined historical minimum to each asset from this payload.
        r=calculate_zakat_mal(d)
        self.assertEqual(r['status'],'INCOMPLETE_DATA',r)
        self.assertNotIn('nominal_zakat',r)
        self.assertIn('pemeriksaan ahli',r['reasons'][0])

    def test_personal_good_acquired_later_does_not_block_old_savings(self):
        d=base()
        d['aset'].append({'id':'P1','nama':'Barang pribadi','jenis':'barang',
                          'tujuan':'pribadi','nilai_rupiah':10000000,
                          'tanggal_mulai_milik':'2026-10-01','kepemilikan_penuh':True})
        r=calculate_zakat_mal(d)
        self.assertEqual(r['status'],'SUCCESS',r)
        self.assertEqual(r['basis_zakat'],170000000)
        self.assertEqual(r['nominal_zakat'],4250000)

    def test_multiple_savings_owned_before_history_still_allowed(self):
        d=base()
        d['aset'][0]['nilai_rupiah']=140000000
        d['aset'].append({'id':'A2','nama':'Tabungan kedua','jenis':'uang',
                          'tujuan':'simpanan','nilai_rupiah':30000000,
                          'tanggal_mulai_milik':'2025-07-01','kepemilikan_penuh':True})
        r=calculate_zakat_mal(d)
        self.assertEqual(r['status'],'SUCCESS',r)
        self.assertEqual(r['basis_zakat'],170000000)
        self.assertTrue(r['haul_terpenuhi'])

    def test_later_deposit_in_existing_account_does_not_restart_haul(self):
        d=base()
        d['riwayat']=history(140000000)
        d['riwayat']['catatan'][-1]['minimum_basis']=170000000
        r=calculate_zakat_mal(d)
        self.assertEqual(r['status'],'SUCCESS',r)
        self.assertTrue(r['haul_terpenuhi'])
        self.assertEqual(r['bukti_haul']['mulai_nisab_berkelanjutan'],'2025-11-01')
        self.assertEqual(r['nominal_zakat'],4250000)

    def test_early_saving_below_nisab_does_not_start_haul(self):
        d=base()
        d['riwayat']=history(170000000)
        for entry in d['riwayat']['catatan'][:30]:
            entry['minimum_basis']=50000000
        r=calculate_zakat_mal(d)
        self.assertEqual(r['status'],'SUCCESS',r)
        self.assertFalse(r['haul_terpenuhi'])
        self.assertEqual(r['bukti_haul']['mulai_nisab_berkelanjutan'],'2025-12-01')
        self.assertIsNone(r['nominal_zakat'])

    def test_ZP01(self):
        r=calculate_zakat_perdagangan(base('zakat_perdagangan')); self.assertEqual(r['status'],'SUCCESS',r)
        self.assertEqual((r['total_aset_terhitung'],r['total_pengurang'],r['basis_zakat'],r['nominal_zakat']),(300000000,40000000,260000000,6500000))
        self.assertEqual(r['aturan_aktif'],['AS03','AS04','AS05','AS07','ZK01'])

    def test_ZP02_operational(self):
        d=base('zakat_perdagangan'); d['aset'].append({'id':'B5','nama':'Kendaraan operasional','jenis':'barang','tujuan':'operasional','nilai_rupiah':50000000,'kepemilikan_penuh':True})
        r=calculate_zakat_perdagangan(d); self.assertEqual(r['status'],'SUCCESS',r); self.assertEqual(r['basis_zakat'],260000000)
        self.assertEqual([x['aturan'] for x in r['aset']].count('AS07'),2)

    def test_ZP03_inventory_vehicle(self):
        d=base('zakat_perdagangan'); d['aset'].append({'id':'B5','nama':'Mobil dagang','jenis':'barang','tujuan':'dijual_kembali','nilai_rupiah':30000000,'kepemilikan_penuh':True})
        d['riwayat']=history(290000000); r=calculate_zakat_perdagangan(d)
        self.assertEqual(r['status'],'SUCCESS',r); self.assertEqual(r['basis_zakat'],290000000); self.assertEqual(r['aset'][-1]['aturan'],'AS03')

    def test_ZP04_long_debt(self):
        r=calculate_zakat_perdagangan(base('zakat_perdagangan')); self.assertEqual(r['status'],'SUCCESS',r)
        self.assertEqual(r['utang'][1]['pengurang'],0)

    def test_ZP05_installment(self):
        d=base('zakat_perdagangan'); d['utang'][1]['angsuran']=[{'nominal':10000000,'tanggal_jatuh_tempo':'2027-01-01'}, {'nominal':90000000,'tanggal_jatuh_tempo':'2029-01-01'}]; d['utang'][1]['jadwal_lengkap']=True
        d['riwayat']=history(250000000); r=calculate_zakat_perdagangan(d)
        self.assertEqual(r['status'],'SUCCESS',r); self.assertEqual(r['total_pengurang'],50000000); self.assertEqual(r['nominal_zakat'],6250000)

    def test_ZP06_debt_exceeds_assets(self):
        d=base('zakat_perdagangan'); d['utang'][0]['nominal']=400000000; d['riwayat']=history(0)
        r=calculate_zakat_perdagangan(d); self.assertEqual(r['status'],'SUCCESS',r); self.assertEqual(r['basis_zakat'],0); self.assertNotIn('ZK01',r['aturan_aktif']); self.assertIsNone(r['nominal_zakat'])

    def test_ZP07_below(self):
        d=base('zakat_perdagangan'); d['utang'][0]['nominal']=200000000; d['riwayat']=history(100000000)
        r=calculate_zakat_perdagangan(d); self.assertEqual(r['status'],'SUCCESS',r); self.assertFalse(r['nisab_terpenuhi']); self.assertNotIn('ZK01',r['aturan_aktif'])

    def test_ZP08_problem_receivable(self):
        d=base('zakat_perdagangan'); d['aset'][2]['tujuan']='piutang_bermasalah'
        self.assertEqual(calculate_zakat_perdagangan(d)['status'],'OUT_OF_SCOPE')

    def test_validation_and_duplicates(self):
        d=base(); d['tanggal_perhitungan']='2026-02-30'; self.assertEqual(calculate_zakat_mal(d)['status'],'INVALID_INPUT')
        d=base(); d['aset'][0]['tanggal_mulai_milik']='2027-01-01'; self.assertEqual(calculate_zakat_mal(d)['status'],'INVALID_INPUT')
        d=base(); d['aset'][0]['nilai_rupiah']=-1; self.assertEqual(calculate_zakat_mal(d)['status'],'INVALID_INPUT')
        d=base(); d['aset'][0]['nilai_rupiah']=1.5; self.assertEqual(calculate_zakat_mal(d)['status'],'INVALID_INPUT')
        d=base(); d['aset'].append(copy.deepcopy(d['aset'][0])); self.assertEqual(calculate_zakat_mal(d)['status'],'INVALID_INPUT')
        d=base(); duplicate=copy.deepcopy(d['aset'][0]); duplicate['id']='OTHER'; d['aset'].append(duplicate); self.assertEqual(calculate_zakat_mal(d)['status'],'INVALID_INPUT')
        d=base('zakat_perdagangan'); d['utang'].append(copy.deepcopy(d['utang'][0])); self.assertEqual(calculate_zakat_perdagangan(d)['status'],'INVALID_INPUT')

    def test_precise_decimals_and_rounding(self):
        d=base(); d['aset'][0]['nilai_rupiah']='170000000.20'; d['riwayat']=history('170000000.20')
        r=calculate_zakat_mal(d); self.assertEqual(r['status'],'SUCCESS',r); self.assertEqual(r['basis_zakat'],'170000000.2'); self.assertEqual(r['nominal_zakat'],4250000)
        d=base(); d['aset']=[{'id':'E1','nama':'Emas','jenis':'emas','tujuan':'simpanan','berat_emas_gram':'100.5','kadar_emas':'0.9','tanggal_mulai_milik':'2025-01-01','kepemilikan_penuh':True}]
        d['riwayat']=history('90.45','gram_emas_murni'); r=calculate_zakat_mal(d)
        self.assertEqual(r['status'],'SUCCESS',r); self.assertEqual(r['zakat_emas_gram'],'2.26125')

    def test_disconnect_no_fallback(self):
        r=calculate_zakat_mal(base(),JenaService('http://127.0.0.1:1/hikmah'))
        self.assertEqual(r['status'],'CONNECTION_ERROR'); self.assertNotIn('nominal_zakat',r)

    def test_cleanup_and_case_isolation(self):
        s=JenaService(); a=calculate_zakat_mal(base(),s); b=calculate_zakat_mal(base(),s)
        self.assertEqual(a['status'],'SUCCESS',a); self.assertEqual(b['status'],'SUCCESS',b); self.assertNotEqual(a['case_uri'],b['case_uri'])
        self.assertFalse(s.execute_query(f'ASK {{ <{a["case_uri"]}> ?p ?o }}')['boolean'])
        self.assertFalse(s.execute_query(f'ASK {{ <{b["case_uri"]}> ?p ?o }}')['boolean'])

    def test_simultaneous_case_isolation(self):
        import uuid
        s=JenaService(); a='urn:hikmah:case:'+uuid.uuid4().hex; b='urn:hikmah:case:'+uuid.uuid4().hex
        personal=base(); trade=base('zakat_perdagangan')
        try:
            s.insert_facts(build_zakat_rdf(personal,a)); s.insert_facts(build_zakat_rdf(trade,b))
            self.assertEqual([x['aturan'] for x in classify_assets(personal,a,s)],['AS01'])
            self.assertEqual([x['aturan'] for x in classify_assets(trade,b,s)],['AS04','AS03','AS05','AS07'])
            self.assertTrue(all(x['uri'].startswith(a+':') for x in classify_assets(personal,a,s)))
        finally: s.delete_case(a); s.delete_case(b)

    def test_mutation_between_stages_rejected(self):
        class Mutate(JenaService):
            def insert_facts(self, graph):
                super().insert_facts(graph)
                for case in graph.subjects(__import__('rdflib').URIRef(KBR+'nisabTerpenuhi'),None):
                    self.case=str(case)
                    self.execute_update(f'PREFIX k: <{KBR}> DELETE {{ ?a k:tujuanKepemilikan ?v }} INSERT {{ ?a k:tujuanKepemilikan "kas_usaha" }} WHERE {{ <{case}> k:memilikiAset ?a . ?a k:tujuanKepemilikan ?v }}')
        s=Mutate(); r=calculate_zakat_mal(base(),s); self.assertEqual(r['status'],'INFERENCE_CONFLICT',r)
        self.assertFalse(s.execute_query(f'ASK {{ <{s.case}> ?p ?o }}')['boolean'])

    def test_added_asset_between_stages_rejected(self):
        class AddAsset(JenaService):
            def insert_facts(self, graph):
                super().insert_facts(graph)
                for case in graph.subjects(__import__('rdflib').URIRef(KBR+'nisabTerpenuhi'),None):
                    self.case=str(case)
                    self.execute_update(f'PREFIX k: <{KBR}> INSERT DATA {{ <{case}> k:memilikiAset <{case}:unexpected> . <{case}:unexpected> a k:Uang; k:tujuanKepemilikan "simpanan" }}')
        s=AddAsset(); r=calculate_zakat_mal(base(),s); self.assertEqual(r['status'],'INFERENCE_CONFLICT',r)
        self.assertFalse(s.execute_query(f'ASK {{ ?s ?p ?o FILTER(STRSTARTS(STR(?s), "{s.case}")) }}')['boolean'])

    def test_cleanup_after_reasoning_error(self):
        class FailAfterInsert(JenaService):
            def insert_facts(self, graph):
                super().insert_facts(graph)
                for case in graph.subjects(__import__('rdflib').RDF.type,__import__('rdflib').URIRef(KBR+'KasusZakatPribadi')):
                    self.case=str(case)
            def get_inferences(self, case_uri): raise JenaError('simulated failure')
        s=FailAfterInsert(); r=calculate_zakat_mal(base(),s)
        self.assertEqual(r['status'],'REASONING_ERROR',r)
        self.assertFalse(JenaService().execute_query(f'ASK {{ ?s ?p ?o FILTER(STRSTARTS(STR(?s), "{s.case}")) }}')['boolean'])


if __name__ == '__main__': unittest.main(verbosity=2)
