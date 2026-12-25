"""Single paternal grandchild replacement under a closed KHI 185 policy."""
import unittest

from fastapi.testclient import TestClient
from rdflib import Graph

from backend.main import app
from engine.jena_service import JenaService
from engine.warisan import calculate_inheritance
from scripts.add_only_grandchild_khi_policy import build
from scripts.repair_protege_swrl import migration_present
from tests.test_tahap3c import core_case


def only_grandchild(gender='laki_laki', amount=120_000_000):
    role = 'cucu_' + gender + '_garis_putra'
    data = core_case([role, 'anak_laki_laki'], amount=amount)
    grandchild, parent = data['ahli_waris']
    grandchild.update(generasi=2, melalui_anak_id=parent['id'], jenis_kelamin=gender)
    parent['hidup_saat_pewaris_wafat'] = False
    data['fakta_kasus'].update(
        jumlahCucuLakiLakiGarisPutra=int(gender == 'laki_laki'),
        jumlahCucuPerempuanGarisPutra=int(gender == 'perempuan'),
        jumlahAnak=0, jumlahAnakLakiLaki=0,
        kondisiGenerasiCucuTerverifikasi=True,
        jumlahNenekPenerimaLayak=0, kondisiNenekSudahDiverifikasi=True)
    return data


class OnlyGrandchildKhi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        if not cls.service.check_connection():
            raise unittest.SkipTest('Fuseki tidak tersedia')

    def test_migration_matches_active_owl(self):
        self.assertTrue(migration_present(
            build(), Graph().parse('HIKMAH_SROIQD_Warisan_Tahap2.owl'), (
                'WR64B_HakFinalCucuLakiLakiPenggantiTunggalKHI',
                'WR64B_HakFinalCucuPerempuanPenggantiTunggalKHI')))

    def test_single_grandchild_with_deceased_parent_is_only_recipient(self):
        for gender in ('laki_laki', 'perempuan'):
            with self.subTest(gender=gender):
                result = calculate_inheritance(only_grandchild(gender), self.service)
                self.assertEqual(result['status'], 'SUCCESS', result)
                self.assertEqual(result['pembagian_individual'][0]['id'], 'p0')
                self.assertEqual(result['pembagian_individual'][0]['nominal'], 120_000_000)
                self.assertEqual(result['kandidat'][1]['status_data'], 'WAFAT_SEBELUM_PEWARIS')
                self.assertEqual(len(result['pembagian_individual']), 1)
                self.assertTrue(result['decisions'][0]['sources'])
                self.assertFalse(self.service.execute_query(
                    f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean'])

    def test_unverified_or_living_intermediary_must_not_be_promoted(self):
        for change in (
            lambda d: d['ahli_waris'][1].update(hidup_saat_pewaris_wafat=True),
            lambda d: d['ahli_waris'][1].update(hubungan_keluarga_terverifikasi=False),
            lambda d: d['fakta_kasus'].update(kondisiGenerasiCucuTerverifikasi=False),
            lambda d: d['fakta_kasus'].update(jumlahCucuLakiLakiGarisPutra=0),
            lambda d: d.update(ada_ahli_waris_lain=True),
        ):
            data = only_grandchild()
            change(data)
            result = calculate_inheritance(data, self.service)
            self.assertNotEqual(result['status'], 'SUCCESS', result)
            self.assertNotIn('pembagian_individual', result)
        data = only_grandchild()
        data['ahli_waris'].append(dict(data['ahli_waris'][0], id='gc2',
                                       melalui_anak_id='p1'))
        data['fakta_kasus']['jumlahCucuLakiLakiGarisPutra'] = 2
        self.assertNotIn('pembagian_individual', calculate_inheritance(data, self.service))

    def test_api_nominal_and_parent_kept_as_factual_roster(self):
        result = TestClient(app).post('/api/warisan', json=only_grandchild()).json()
        self.assertEqual(result['status'], 'SUCCESS', result)
        self.assertEqual(result['pembagian_individual'][0]['nominal'], 120_000_000)
        self.assertEqual(len(result['kandidat']), 2)


if __name__ == '__main__':
    unittest.main()
