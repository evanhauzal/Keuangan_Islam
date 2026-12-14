import copy
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app
from test_csp import case, individual_case
from test_zakat import base
import test_warisan


class APITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.client=TestClient(app)
    def post(self,path,data): return self.client.post(path,json=data).json()
    def test_health_and_pages(self):
        self.assertEqual(self.client.get('/api/health').json()['status'],'OK')
        for page in ['/','/warisan.html','/zakat-mal.html','/zakat-perdagangan.html','/static/script.js','/static/warisan-individual.js','/docs']:
            self.assertEqual(self.client.get(page).status_code,200)
    def test_warisan(self):
        r=self.post('/api/warisan',case()); self.assertEqual(r['status'],'SUCCESS',r);self.assertEqual(r['harta_bersih'],600000000)
    def test_aul_radd(self):
        fixture=test_warisan.IntegrationLanjutan()
        for n,method in [(7,'aul'),(5,'radd')]:
            r=self.post('/api/warisan',fixture.case(n)); self.assertEqual(r['status'],'SUCCESS',r); self.assertEqual(r['metode_pembagian'],method)
    def test_zakat(self):
        for kind,path,amount in [('zakat_mal','zakat-mal',4250000),('zakat_perdagangan','zakat-perdagangan',6500000)]:
            r=self.post('/api/'+path,base(kind)); self.assertEqual(r['status'],'SUCCESS',r);self.assertEqual(r['nominal_zakat'],amount)
        d=base();d['aset'][0]['nilai_rupiah']=127499999;d['riwayat']=__import__('test_zakat').history(127499999)
        r=self.post('/api/zakat-mal',d);self.assertIsNone(r['nominal_zakat']);self.assertEqual(r['status_kewajiban'],'BELUM_DAPAT_DITENTUKAN')
    def test_csp_recomputes(self):
        d=case();r=self.post('/api/csp/distribusi-aset',{'warisan':d,'residual':{'kewajiban_selesai':True,'aset':d['aset']}})
        self.assertIn(r['status'],('OPTIMAL','FEASIBLE')); self.assertEqual([x['total'] for x in r['alokasi']],[300000000,300000000])
        d['pembagian']=[{'nominal_individual':[600000000]}];self.assertEqual(self.post('/api/csp/distribusi-aset',{'warisan':d,'residual':{'kewajiban_selesai':True,'aset':d['aset']}})['status'],'INVALID_INPUT')
    def test_individual_api_and_csp_recomputes(self):
        d = individual_case()
        w = self.post('/api/warisan', d)
        self.assertEqual(w['status'], 'SUCCESS', w)
        self.assertEqual(w['total_harta'], 650000000)
        self.assertEqual(w['total_utang'], 50000000)
        self.assertEqual(w['harta_bersih'], 600000000)
        self.assertEqual([p['id'] for p in w['pembagian_individual']], ['p1', 'p2'])
        self.assertTrue(w['trace'])
        residual = {
            'kewajiban_selesai': True,
            'penerima_ids': ['p1', 'p2'],
            'aset': [
                {'nama': 'Rumah', 'jenis': 'barang', 'nilai_rupiah': 300000000},
                {'nama': 'Mobil', 'jenis': 'barang', 'nilai_rupiah': 150000000},
                {'nama': 'Tunai', 'jenis': 'uang', 'nilai_rupiah': 150000000},
            ],
        }
        c = self.post('/api/csp/distribusi-aset', {'warisan': d, 'residual': residual})
        self.assertIn(c['status'], ('OPTIMAL', 'FEASIBLE'), c)
        self.assertEqual([x['id'] for x in c['alokasi']], ['p1', 'p2'])
        self.assertEqual([x['total'] for x in c['alokasi']], [300000000, 300000000])
        bad_ids = dict(residual, penerima_ids=['p1', 'p999'])
        self.assertEqual(self.post('/api/csp/distribusi-aset', {'warisan': d, 'residual': bad_ids})['status'], 'INVALID_INPUT')
    def test_errors(self):
        d=case();d['aset'][0]['nilai_rupiah']=-1;self.assertEqual(self.post('/api/warisan',d)['status'],'INVALID_INPUT')
        d=case();del d['keluarga']['ayah_hidup'];self.assertEqual(self.post('/api/warisan',d)['status'],'INCOMPLETE_DATA')
        d=case();d['ada_ahli_waris_lain']=True;self.assertEqual(self.post('/api/warisan',d)['status'],'OUT_OF_SCOPE')
        d=base();d['nisab_terpenuhi']=True;self.assertEqual(self.post('/api/zakat-mal',d)['status'],'INVALID_INPUT')
    def test_unavailable(self):
        with patch.dict(os.environ,{'FUSEKI_URL':'http://127.0.0.1:1/hikmah'}):
            self.assertEqual(self.client.get('/api/health').json()['status'],'CONNECTION_ERROR')
            self.assertEqual(self.post('/api/warisan',case())['status'],'CONNECTION_ERROR')


if __name__=='__main__':unittest.main()
