"""Live regressions: a candidate/blocked marker is not a final entitlement."""
import unittest

from engine.jena_service import JenaError, JenaService
from engine.warisan import calculate_inheritance
from tests.test_tahap3c import core_case
from fastapi.testclient import TestClient
from backend.main import app


class ReviewBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = JenaService()
        try:
            if not cls.service.check_connection():
                raise unittest.SkipTest('Fuseki tidak tersedia')
        except JenaError as exc:
            raise unittest.SkipTest('Fuseki tidak tersedia: ' + str(exc))

    def assert_review(self, data):
        result = calculate_inheritance(data, self.service)
        self.assertEqual(result['status'], 'NEEDS_EXPERT_REVIEW', result)
        self.assertNotIn('pembagian_individual', result)
        self.assertIn('kandidat', result)
        self.assertTrue(result['reasons'])
        return result

    def test_parents_only_without_grandmother_verification_remains_review(self):
        result = self.assert_review(core_case(['ayah', 'ibu']))
        self.assertEqual(len(result['kandidat']), 2)
        self.assertIn('p0', result['reasons'][0])

    def test_spouse_daughter_and_siblings_still_needs_final_decisions(self):
        data = core_case(['istri', 'anak_perempuan', 'saudara_kandung_laki_laki',
                          'saudara_kandung_perempuan'])
        data['ahli_waris'][2]['jenis_kelamin'] = 'laki_laki'
        data['fakta_kasus'].update(jumlahSaudaraKandungLakiLaki=1,
                                   jumlahSaudaraKandungPerempuan=1,
                                   jumlahNenekPenerimaLayak=0,
                                   kondisiNenekSudahDiverifikasi=True)
        result = self.assert_review(data)
        self.assertEqual(len(result['kandidat']), 4)

    def test_inferred_grandson_hijab_without_final_kb_decision_stays_review(self):
        data = core_case(['istri', 'anak_laki_laki', 'anak_perempuan'])
        son = data['ahli_waris'][1]
        data['ahli_waris'].append(dict(son, id='grandson',
                                       hubungan='cucu_laki_laki_garis_putra',
                                       generasi=2, melalui_anak_id=son['id']))
        data['fakta_kasus'].update(jumlahCucuLakiLakiGarisPutra=1,
                                   kondisiGenerasiCucuTerverifikasi=False,
                                   jumlahNenekPenerimaLayak=0,
                                   kondisiNenekSudahDiverifikasi=True)
        result = self.assert_review(data)
        grandson = next(p for p in result['kandidat'] if p['id'] == 'grandson')
        self.assertEqual(grandson['status_data'], 'TERHALANG')
        self.assertIn('TerhalangOlehAnakLakiLaki', grandson['kelas_inferensi'])
        self.assertIn('grandson', result['reasons'][0])

    def test_removed_simulation_policy_is_rejected_by_api(self):
        data = core_case(['ayah', 'ibu'])
        data['kebijakan_hukum'] = 'SIMULASI_AKADEMIK'
        result = TestClient(app).post('/api/warisan', json=data).json()
        self.assertEqual(result['status'], 'INVALID_INPUT', result)
        self.assertNotIn('pembagian_individual', result)


if __name__ == '__main__':
    unittest.main()
