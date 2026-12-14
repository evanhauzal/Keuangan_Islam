import copy
import unittest
from unittest.mock import patch
from ortools.sat.python import cp_model
from engine.csp_solver import distribute_assets
from engine.warisan import calculate_inheritance


def case():
    return {'jenis_kelamin_pewaris':'laki_laki', 'aset':[{'nama':'Rumah','jenis':'barang','nilai_rupiah':300000000},{'nama':'Mobil','jenis':'barang','nilai_rupiah':150000000},{'nama':'Tunai','jenis':'uang','nilai_rupiah':150000000}], 'utang':[], 'biaya_jenazah':0,'kewajiban_lain_terverifikasi':0,'aset_milik_pewaris_terverifikasi':True,'ada_ahli_waris_lain':False,'ada_sengketa_atau_kondisi_khusus':False,'keluarga':{'jumlah_istri':0,'jumlah_suami':0,'jumlah_anak_laki_laki':2,'jumlah_anak_perempuan':0,'ayah_hidup':False,'ibu_hidup':False,'jumlah_saudara_kandung':1,'jumlah_saudara_seayah':0,'jumlah_saudara_seibu':0}}


def individual_case():
    return {
        'jenis_kelamin_pewaris': 'laki_laki',
        'aset': [
            {'nama': 'Rumah', 'jenis': 'barang', 'nilai_rupiah': 300000000},
            {'nama': 'Mobil', 'jenis': 'barang', 'nilai_rupiah': 150000000},
            {'nama': 'Tunai', 'jenis': 'uang', 'nilai_rupiah': 200000000},
        ],
        'utang': [{'nama': 'Utang usaha', 'nominal': 50000000}],
        'biaya_jenazah': 0,
        'kewajiban_lain_terverifikasi': 0,
        'aset_milik_pewaris_terverifikasi': True,
        'ada_ahli_waris_lain': False,
        'ada_sengketa_atau_kondisi_khusus': False,
        'kebijakan_hukum': 'KHI_REVIEW',
        'ahli_waris': [
            {'id': 'p1', 'hubungan': 'anak_laki_laki', 'jenis_kelamin': 'laki_laki',
             'hidup_saat_pewaris_wafat': True, 'hubungan_keluarga_terverifikasi': True, 'penghalang_waris': False},
            {'id': 'p2', 'hubungan': 'anak_laki_laki', 'jenis_kelamin': 'laki_laki',
             'hidup_saat_pewaris_wafat': True, 'hubungan_keluarga_terverifikasi': True, 'penghalang_waris': False},
        ],
        'fakta_kasus': {
            'faktaSilsilahLengkap': True, 'ayahHidup': False, 'ibuHidup': False, 'kakekDariAyahHidup': False,
            'adaHartaBersama': False, 'adaWasiatTerverifikasi': False,
            'jumlahIstri': 0, 'jumlahSuami': 0,
            'jumlahAnak': 2, 'jumlahAnakLakiLaki': 2, 'jumlahAnakPerempuan': 0,
            'jumlahCucuLakiLakiGarisPutra': 0, 'jumlahCucuPerempuanGarisPutra': 0,
            'jumlahSaudaraKandungLakiLaki': 0, 'jumlahSaudaraKandungPerempuan': 0,
            'jumlahSaudaraSeayahLakiLaki': 0, 'jumlahSaudaraSeayahPerempuan': 0,
            'jumlahSaudaraSeibuTotal': 0,
        },
    }


class CSPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=case(); cls.inheritance=calculate_inheritance(cls.data,extended=True)
        assert cls.inheritance['status']=='SUCCESS', cls.inheritance
        cls.ind_data = individual_case()
        cls.ind_inheritance = calculate_inheritance(cls.ind_data, extended=True)
        assert cls.ind_inheritance['status'] == 'SUCCESS', cls.ind_inheritance
    def residual(self): return {'kewajiban_selesai':True,'aset':copy.deepcopy(self.data['aset'])}
    def test_feasible_and_no_duplicates(self):
        r=distribute_assets(self.inheritance,self.data,self.residual()); self.assertIn(r['status'],('OPTIMAL','FEASIBLE'))
        self.assertEqual(sorted(a['nama'] for h in r['alokasi'] for a in h['aset']),['Mobil','Rumah'])
        self.assertEqual([x['total'] for x in r['alokasi']],[300000000,300000000]); self.assertEqual(sum(x['uang'] for x in r['alokasi']),150000000)
        self.assertTrue(all(type(x['uang']) is int for x in r['alokasi'])); self.assertTrue(all('Saudara' not in x['nama'] for x in r['alokasi']))
    def test_individual_pathway_csp_and_id_matching(self):
        residual = {
            'kewajiban_selesai': True,
            'penerima_ids': ['p1', 'p2'],
            'aset': [
                {'nama': 'Rumah', 'jenis': 'barang', 'nilai_rupiah': 300000000},
                {'nama': 'Mobil', 'jenis': 'barang', 'nilai_rupiah': 150000000},
                {'nama': 'Tunai', 'jenis': 'uang', 'nilai_rupiah': 150000000},
            ],
        }
        r = distribute_assets(self.ind_inheritance, self.ind_data, residual)
        self.assertIn(r['status'], ('OPTIMAL', 'FEASIBLE'), r)
        self.assertEqual([x['id'] for x in r['alokasi']], ['p1', 'p2'])
        self.assertEqual([x['total'] for x in r['alokasi']], [300000000, 300000000])
        self.assertEqual(sorted(a['nama'] for h in r['alokasi'] for a in h['aset']), ['Mobil', 'Rumah'])
    def test_individual_csp_rejects_mismatched_recipient_ids(self):
        residual = {
            'kewajiban_selesai': True,
            'penerima_ids': ['p1', 'p99'],
            'aset': [
                {'nama': 'Rumah', 'jenis': 'barang', 'nilai_rupiah': 300000000},
                {'nama': 'Mobil', 'jenis': 'barang', 'nilai_rupiah': 150000000},
                {'nama': 'Tunai', 'jenis': 'uang', 'nilai_rupiah': 150000000},
            ],
        }
        r = distribute_assets(self.ind_inheritance, self.ind_data, residual)
        self.assertEqual(r['status'], 'INVALID_INPUT')
        broken = copy.deepcopy(self.ind_inheritance)
        broken['pembagian_individual'][1]['id'] = 'p1'
        r2 = distribute_assets(broken, self.ind_data, {'kewajiban_selesai': True, 'aset': residual['aset']})
        self.assertEqual(r2['status'], 'INVALID_INPUT')
    def test_infeasible(self):
        d=copy.deepcopy(self.data); d['aset']=[{'nama':'Rumah','jenis':'barang','nilai_rupiah':400000000},{'nama':'Mobil','jenis':'barang','nilai_rupiah':200000000}]
        r=distribute_assets(self.inheritance,d,{'kewajiban_selesai':True,'aset':d['aset']}); self.assertEqual(r['status'],'INFEASIBLE')
    def test_inconsistent_or_fictional(self):
        a=self.residual();a['aset'][2]['nilai_rupiah']-=1
        self.assertEqual(distribute_assets(self.inheritance,self.data,a)['status'],'INVALID_INPUT')
        a=self.residual();a['aset'][0]['nama']='Fiktif';self.assertEqual(distribute_assets(self.inheritance,self.data,a)['status'],'INVALID_INPUT')
        a=self.residual();a['kewajiban_selesai']=False;self.assertEqual(distribute_assets(self.inheritance,self.data,a)['status'],'INVALID_INPUT')
    def test_timeout_unknown(self):
        with patch('engine.csp_solver.cp_model.CpSolver.solve',return_value=cp_model.UNKNOWN):
            r=distribute_assets(self.inheritance,self.data,self.residual()); self.assertEqual(r['status'],'UNKNOWN'); self.assertNotIn('alokasi',r)


if __name__ == '__main__': unittest.main()
