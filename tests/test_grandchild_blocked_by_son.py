"""Final per-ID hijab (WR65): paternal grandchild blocked by a living parent son."""
import copy
import unittest

from fastapi.testclient import TestClient
from rdflib import Graph

from backend.main import app
from engine.jena_service import JenaService
from engine.warisan import calculate_inheritance
from scripts.add_grandchild_blocked_by_son_policy import build
from scripts.repair_protege_swrl import migration_present
from tests.test_tahap3c import core_case


def son_and_grandchildren(relations=('anak_laki_laki',), grandchildren=('cucu_laki_laki_garis_putra',),
                          parent_idx=0, amount=120_000_000):
    data = core_case(list(relations), amount=amount)
    parent = data['ahli_waris'][parent_idx]
    for i, gc_rel in enumerate(grandchildren):
        data['ahli_waris'].append({
            'id': f'gc{i}',
            'hubungan': gc_rel,
            'jenis_kelamin': 'laki_laki' if gc_rel == 'cucu_laki_laki_garis_putra' else 'perempuan',
            'hidup_saat_pewaris_wafat': True,
            'hubungan_keluarga_terverifikasi': True,
            'penghalang_waris': False,
            'generasi': 2,
            'melalui_anak_id': parent['id'],
        })
    data['fakta_kasus'].update(
        jumlahCucuLakiLakiGarisPutra=grandchildren.count('cucu_laki_laki_garis_putra'),
        jumlahCucuPerempuanGarisPutra=grandchildren.count('cucu_perempuan_garis_putra'),
        kondisiGenerasiCucuTerverifikasi=True,
        jumlahNenekPenerimaLayak=0,
        kondisiNenekSudahDiverifikasi=True,
    )
    return data


class GrandchildBlockedBySon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        if not cls.service.check_connection():
            raise unittest.SkipTest('Fuseki tidak tersedia')

    def test_migration_matches_active_owl(self):
        self.assertTrue(migration_present(
            build(), Graph().parse('HIKMAH_SROIQD_Warisan_Tahap2.owl'), (
                'WR65A_HijabCucuLakiLakiGarisPutraOlehAyahHidup',
                'WR65B_HijabCucuPerempuanGarisPutraOlehAyahHidup')))

    def test_son_and_paternal_grandchild_success_with_blocked_output(self):
        for gc_rel in ('cucu_laki_laki_garis_putra', 'cucu_perempuan_garis_putra'):
            with self.subTest(gc_rel=gc_rel):
                data = son_and_grandchildren(('anak_laki_laki',), (gc_rel,))
                result = calculate_inheritance(data, self.service)
                self.assertEqual(result['status'], 'SUCCESS', result)
                self.assertEqual(result['pembagian_individual'], [
                    {'id': 'p0', 'hubungan': 'anak_laki_laki', 'bagian': '1',
                     'nominal': 120_000_000, 'aturan': 'WR07'}
                ])
                self.assertEqual(result['total_distribusi'], 120_000_000)
                self.assertEqual(len(result['ahli_waris_terhalang']), 1)
                self.assertEqual(result['ahli_waris_terhalang'][0]['ids'], ['gc0'])
                self.assertEqual(result['ahli_waris_terhalang'][0]['nominal'], 0)
                self.assertEqual(result['ahli_waris_terhalang'][0]['aturan'], 'WR65')
                self.assertFalse(self.service.execute_query(
                    f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])

    def test_spouse_children_and_both_paternal_grandchildren(self):
        data = son_and_grandchildren(
            ('istri', 'anak_laki_laki', 'anak_perempuan'),
            ('cucu_laki_laki_garis_putra', 'cucu_perempuan_garis_putra'),
            parent_idx=1,
            amount=240_000_000,
        )
        result = calculate_inheritance(data, self.service)
        self.assertEqual(result['status'], 'SUCCESS', result)
        self.assertEqual({p['id']: p['nominal'] for p in result['pembagian_individual']}, {
            'p0': 30_000_000,
            'p1': 140_000_000,
            'p2': 70_000_000,
        })
        self.assertEqual(result['total_distribusi'], 240_000_000)
        self.assertEqual(sorted(result['ahli_waris_terhalang'][0]['ids']), ['gc0', 'gc1'])
        self.assertEqual(result['ahli_waris_terhalang'][0]['nominal'], 0)

    def test_boundaries_stay_review(self):
        unverified = son_and_grandchildren()
        unverified['fakta_kasus']['kondisiGenerasiCucuTerverifikasi'] = False
        r1 = calculate_inheritance(unverified, self.service)
        self.assertEqual(r1['status'], 'NEEDS_EXPERT_REVIEW', r1)
        self.assertNotIn('pembagian_individual', r1)

        maternal = son_and_grandchildren(('anak_laki_laki', 'anak_perempuan'), ())
        maternal['ahli_waris'].append({
            'id': 'gc_m', 'hubungan': 'cucu_perempuan_garis_putri', 'jenis_kelamin': 'perempuan',
            'hidup_saat_pewaris_wafat': True, 'hubungan_keluarga_terverifikasi': True,
            'penghalang_waris': False, 'generasi': 2, 'melalui_anak_id': 'p1',
        })
        maternal['kebijakan_hukum'] = 'SUNNI_KLASIK_REVIEW'
        r2 = calculate_inheritance(maternal, self.service)
        self.assertEqual(r2['status'], 'NEEDS_EXPERT_REVIEW', r2)
        self.assertNotIn('pembagian_individual', r2)

    def test_api_and_csp_with_blocked_grandchild(self):
        client = TestClient(app)
        data = copy.deepcopy(son_and_grandchildren(('anak_laki_laki',), ('cucu_laki_laki_garis_putra',), amount=300_000_000))
        data['aset'] = [
            {'nama': 'Rumah', 'jenis': 'barang', 'nilai_rupiah': 200_000_000},
            {'nama': 'Tunai', 'jenis': 'uang', 'nilai_rupiah': 100_000_000},
        ]
        w = client.post('/api/warisan', json=data).json()
        self.assertEqual(w['status'], 'SUCCESS', w)
        self.assertEqual(w['ahli_waris_terhalang'][0]['ids'], ['gc0'])
        c = client.post('/api/csp/distribusi-aset', json={
            'warisan': data,
            'residual': {'kewajiban_selesai': True, 'aset': data['aset'], 'penerima_ids': ['p0']},
        }).json()
        self.assertIn(c['status'], ('OPTIMAL', 'FEASIBLE'), c)
        self.assertEqual(c['alokasi'][0]['id'], 'p0')
        self.assertEqual(c['alokasi'][0]['total'], 300_000_000)


if __name__ == '__main__':
    unittest.main()
