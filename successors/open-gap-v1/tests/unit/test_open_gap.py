"""Authored small examples; no source cohort or complete new matrix."""
from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import record
import kernel
import audit

def toy():
    blocks = [dict(block_id='toy:block:1', record='toy', block_number=1, gamma=F(1), points=[(1, 0, 0), (2, 1000, 10000)]),
              dict(block_id='toy:block:2', record='toy', block_number=2, gamma=F(2), points=[(3, 2000, 50000), (4, 3000, 70000)])]
    ancestor = record.ancestor('audit')
    spec = {'case_id': 'toy', 'records': ['toy'], 'sharing': 'record'}
    lay = ancestor.layout_for(spec, blocks)
    refs = [({'kind': 'BRIDGE_UPPER', 'left_block': blocks[0]['block_id'], 'right_block': blocks[1]['block_id']}, F(1, 4)),
            ({'kind': 'OBS_UPPER', 'block_id': blocks[0]['block_id'], 'source_row': 2}, F(1, 4)),
            ({'kind': 'OBS_LOWER', 'block_id': blocks[1]['block_id'], 'source_row': 3}, F(1, 2)),
            ({'kind': 'OBS_UPPER', 'block_id': blocks[1]['block_id'], 'source_row': 4}, F(1, 4))]
    case = {**spec, 'layout': record.pack(lay), 'minimum_adjustment_mm': '1/2',
            'primal_vector': {'E': '1/2', 'z0': '1', 'z1': '0', 'r0': '1', 'r1': '3'},
            'dual_support': record.pack([{**ancestor.constraint(ref, lay, blocks), 'weight': w} for ref, w in refs])}
    return case, blocks, ancestor, lay

class OpenGapControls(unittest.TestCase):
    def setUp(self):
        self.case, self.blocks, self.ancestor, self.lay = toy()
        self.x = {n: F(v) for n, v in self.case['primal_vector'].items()}

    def proof(self):
        return record.pack(kernel.obstruction(self.case, self.blocks))

    def check(self, proof):
        return audit.certificate(proof, self.case, self.lay, self.blocks, self.ancestor)

    def test_closed_exact_half_mm_endpoint(self):
        w = audit.evaluate(self.case, self.lay, self.blocks, self.x, False)
        self.assertEqual(w['bridges'][0]['chosen_switch_N'], 1000)
        self.assertEqual(w['source_point_checks'], 4)

    def test_endpoint_rejected_when_strict(self):
        with self.assertRaises(AssertionError):
            audit.evaluate(self.case, self.lay, self.blocks, self.x, True)

    def test_all_optima_positive_opposite_slack(self):
        self.assertEqual(self.check(self.proof()), 1)

    def test_nonconstant_slack_requires_nonnegative_variable(self):
        p = self.proof()
        self.assertTrue(p['nonnegative_variable_weights'])
        self.assertEqual(p['search']['selected_column_order'], 1)
        # z0+r0=2; r0 can range1..2 at E=1/2, while the opposite slack is3-r0.
        for r0 in [F(1), F(3, 2), F(2)]:
            x = {**self.x, 'r0': r0, 'z0': 2-r0}
            audit.evaluate(self.case, self.lay, self.blocks, x, False)
            row = self.ancestor.constraint(p['opposite'], self.lay, self.blocks)
            slack = row['bound']-sum(v*x[n] for n, v in row['coefficients'].items())
            self.assertEqual(slack, 3-r0)
            self.assertGreaterEqual(slack, 1)

    def test_seed_is_exact_midpoint_and_large_allowance(self):
        x = kernel.seed(self.case, self.blocks)
        self.assertEqual(x['E'], F(5, 2))
        self.assertEqual((x['r0'], x['r1']), (1, 2))
        self.assertEqual(audit.expected_seed(self.case, self.lay, self.blocks), x)
        w = audit.evaluate(self.case, self.lay, self.blocks, x, True)
        self.assertEqual(w['bridges'][0]['chosen_switch_N'], 1500)

    def test_arbitrarily_small_positive_mixture_is_interior(self):
        seed = kernel.seed(self.case, self.blocks)
        for eps in [F(1, 2), F(1, 10), F(1, 10**30)]:
            x = kernel.interpolate(self.x, seed, eps)
            w = audit.evaluate(self.case, self.lay, self.blocks, x, True)
            self.assertEqual(x['E'], F(1, 2)+2*eps)
            self.assertGreater(w['bridges'][0]['chosen_switch_N'], 1000)

    def test_delta_rule_meets_requested_accuracy(self):
        seed = kernel.seed(self.case, self.blocks)
        for delta in [F(1), F(1, 10**12)]:
            eps = min(F(1, 2), delta/(seed['E']-self.x['E']))
            x = kernel.interpolate(self.x, seed, eps)
            self.assertLessEqual(x['E']-self.x['E'], delta)
            audit.evaluate(self.case, self.lay, self.blocks, x, True)

    def test_equal_rates_permit_open_switch_with_zero_slacks(self):
        blocks = deepcopy(self.blocks)
        blocks[1]['gamma'] = F(1)
        blocks[1]['points'] = [(3, 2000, 20000), (4, 3000, 30000)]
        lay = self.ancestor.layout_for(self.case, blocks)
        x = {'E': F(0), 'z0': F(0), 'z1': F(0), 'r0': F(1)}
        w = audit.evaluate(self.case, lay, blocks, x, True)
        self.assertTrue(w['bridges'][0]['equal_rates_any_switch'])
        self.assertEqual(w['bridges'][0]['chosen_switch_N'], 1500)

    def test_negative_mixture_is_refused(self):
        with self.assertRaises(AssertionError):
            kernel.interpolate(self.x, kernel.seed(self.case, self.blocks), F(-1, 2))

    def test_zero_mixture_not_claimed_open(self):
        with self.assertRaises(AssertionError):
            kernel.interpolate(self.x, kernel.seed(self.case, self.blocks), F(0))

    def test_coherently_doubled_margin_refused(self):
        p = self.proof()
        p['opposite_slack_lower_bound_mm'] = '2'
        p['search']['attempts'][-1]['margin_mm'] = '2'
        with self.assertRaises(AssertionError):
            self.check(p)

    def test_wrong_signed_combination_refused(self):
        p = self.proof()
        k = next(iter(p['equality_weights']))
        p['equality_weights'][k] = str(F(p['equality_weights'][k])+1)
        with self.assertRaises(AssertionError):
            self.check(p)

    def test_negative_variable_weight_refused(self):
        p = self.proof()
        k = next(iter(p['nonnegative_variable_weights']))
        p['nonnegative_variable_weights'][k] = '-1'
        with self.assertRaises(AssertionError):
            self.check(p)

    def test_changed_source_coordinate_refused(self):
        p = self.proof()
        self.blocks[1]['points'][1] = (4, 3000, 80000)
        with self.assertRaises(AssertionError):
            self.check(p)

    def test_omitting_nonnegative_term_refused(self):
        p = self.proof()
        p['nonnegative_variable_weights'] = {}
        with self.assertRaises(AssertionError):
            self.check(p)

    def test_violated_source_corridor_refused(self):
        with self.assertRaises(AssertionError):
            audit.evaluate(self.case, self.lay, self.blocks, {**self.x, 'E': F(0)}, False)

if __name__ == '__main__':
    unittest.main()
