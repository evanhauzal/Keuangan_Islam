"""A proven, per-ID KB hijab decision is required for final distribution."""
from fractions import Fraction
import unittest

from engine.jena_service import KBR
from engine.warisan import WarisanError, adjudicate_kb_decisions, parse_kb_decisions


CASE = 'urn:hikmah:case:abc123'
PEOPLE = [
    {'id': 'wife', 'hubungan': 'istri'},
    {'id': 'son', 'hubungan': 'anak_laki_laki'},
    {'id': 'grandson', 'hubungan': 'cucu_laki_laki_garis_putra'},
]


def decisions():
    return [
        dict(kind='FIXED', group='istri', role='istri', count=1,
             fraction=Fraction(1, 8), code='WR01', sources=['QS 4:12'],
             **{'class': KBR + 'BagianIstriSeperdelapan'}),
        dict(kind='RESIDUE_WEIGHTED', group='anak_laki_laki', role='anak_laki_laki',
             count=1, weight=2, pool='ashabah_anak', code='WR57',
             sources=['KHI 176'], **{'class': KBR + 'HakFinalResiduAnakLakiLaki4'}),
    ]


def blocked(identifier='grandson', role='cucu_laki_laki_garis_putra'):
    return dict(kind='BLOCKED', group=role,
                relative=CASE + ':kerabat:' + identifier, roles={role},
                label='Cucu garis putra', code='WRX', sources=['sumber ditinjau'],
                **{'class': KBR + 'KeputusanFinalHijabTerverifikasi'})


class FinalBlockedContract(unittest.TestCase):
    def test_relative_final_hijab_allows_other_verified_shares(self):
        shares, method, blocked_output, codes = adjudicate_kb_decisions(
            decisions(), [blocked()], len(PEOPLE), PEOPLE, CASE)
        self.assertEqual(method, 'furudh_ashabah')
        self.assertEqual({g['group_id']: g['bagian'] for g in shares},
                         {'istri': Fraction(1, 8), 'anak_laki_laki': Fraction(7, 8)})
        self.assertEqual(blocked_output[0]['ids'], ['grandson'])
        self.assertEqual(blocked_output[0]['jumlah'], 1)
        self.assertEqual(blocked_output[0]['nominal'], 0)
        self.assertIn('WRX', codes)

    def test_classification_without_final_decision_remains_review(self):
        with self.assertRaises(WarisanError) as caught:
            adjudicate_kb_decisions(decisions(), [], len(PEOPLE), PEOPLE, CASE)
        self.assertEqual(caught.exception.status, 'NEEDS_EXPERT_REVIEW')
        self.assertIn('grandson', str(caught.exception))
        rows = [{'class': KBR + 'TerhalangOlehAnakLakiLaki',
                 'relative': CASE + ':kerabat:grandson'}]
        self.assertEqual(parse_kb_decisions(rows, relative=True), [])

    def test_aggregate_hijab_cannot_prove_an_individual_is_blocked(self):
        case_block = dict(blocked())
        case_block.pop('relative')
        case_block.pop('roles')
        case_block['count'] = 1
        with self.assertRaises(WarisanError) as caught:
            adjudicate_kb_decisions(decisions() + [case_block], [], len(PEOPLE), PEOPLE, CASE)
        self.assertEqual(caught.exception.status, 'NEEDS_EXPERT_REVIEW')

    def test_wrong_role_unknown_id_and_missing_role_fail_closed(self):
        for decision, expected in (
            (blocked(role='saudara_kandung_laki_laki'), 'INFERENCE_CONFLICT'),
            (blocked(identifier='unknown'), 'INFERENCE_CONFLICT'),
            ({**blocked(), 'roles': set()}, 'INSUFFICIENT_KNOWLEDGE'),
        ):
            with self.subTest(decision=decision):
                with self.assertRaises(WarisanError) as caught:
                    adjudicate_kb_decisions(decisions(), [decision], len(PEOPLE), PEOPLE, CASE)
                self.assertEqual(caught.exception.status, expected)

    def test_blocked_id_cannot_also_receive_a_share(self):
        with self.assertRaises(WarisanError) as caught:
            adjudicate_kb_decisions(decisions(), [blocked(identifier='son', role='anak_laki_laki')],
                                    len(PEOPLE), PEOPLE, CASE)
        self.assertEqual(caught.exception.status, 'INFERENCE_CONFLICT')

    def test_blocked_accounting_is_generic_across_relative_roles(self):
        # This exercises the interpreter, not a claim that all these roles
        # already have final hijab rules in the ontology.
        for relation in ('cucu_perempuan_garis_putra', 'saudara_kandung_laki_laki',
                         'saudara_seayah_perempuan', 'saudara_seibu_laki_laki',
                         'kakek_dari_ayah', 'nenek_dari_ibu'):
            with self.subTest(relation=relation):
                person = {'id': 'other', 'hubungan': relation}
                decision = blocked(identifier='other', role=relation)
                shares, _, excluded, _ = adjudicate_kb_decisions(
                    decisions(), [decision], 3, PEOPLE[:2] + [person], CASE)
                self.assertEqual(sum(g['bagian'] for g in shares), Fraction(1))
                self.assertEqual(excluded[0]['ids'], ['other'])
                self.assertEqual(excluded[0]['nominal'], 0)

    def test_final_metadata_is_required_for_hijab(self):
        row = dict(relative=CASE + ':kerabat:grandson',
                   **{'class': KBR + 'KeputusanFinalHijabTerverifikasi'},
                   decisionType='BLOCKED', decisionStatus='FINAL', groupId='cucu',
                   role='cucu_laki_laki_garis_putra', code='WRX', source='sumber ditinjau')
        parsed = parse_kb_decisions([row], relative=True)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]['kind'], 'BLOCKED')
        self.assertEqual(parsed[0]['roles'], {'cucu_laki_laki_garis_putra'})
        for field in ('decisionStatus', 'source'):
            missing = dict(row)
            missing.pop(field)
            if field == 'source':
                with self.assertRaises(WarisanError):
                    parse_kb_decisions([missing], relative=True)
            else:
                self.assertEqual(parse_kb_decisions([missing], relative=True), [])


if __name__ == '__main__':
    unittest.main()
