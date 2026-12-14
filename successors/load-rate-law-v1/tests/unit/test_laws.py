"""Small authored geometry/law controls, never the complete source matrix."""
from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit
import kernel
import record
import sources

P = record.load(record.HERE / 'protocol.json')


def block(name, values, gamma=F(1), record_id='A', cycles=None):
    ns = cycles if cycles is not None else list(range(len(values)))
    return {'block_id': name, 'record': record_id, 'block_number': 1, 'gamma': gamma,
        'points': [(i, n, y) for i, (n, y) in enumerate(zip(ns, values, strict=True))]}


def solve(blocks, sharing='block', ordering='none'):
    spec = {'case_id': 'fixture', 'scope': 'fixture', 'family': 'fixture', 'block_ids': [b['block_id'] for b in blocks],
        'sharing': sharing, 'ordering': ordering}
    pairs = {b['block_id']: kernel.constraints(b, kernel.hull(b['points'])) for b in blocks}
    answer = kernel.analyze(spec, blocks, pairs, P['screens_mm'])
    audit.check_case(record.pack(answer), spec, blocks, P['screens_mm'])
    return answer, spec


class LawControls(unittest.TestCase):
    def test_01_exact_linear_zero_allowance(self):
        c, _ = solve([block('a', [0, 2, 4])])
        self.assertEqual(c['minimum_adjustment_mm'], 0)
        self.assertEqual(c['rate_marginals'][0]['minimum_rate_mm_cycle'], F(2, 10000))

    def test_02_decreasing_source_nonnegative_rate(self):
        c, _ = solve([block('a', [2, 1, 0])])
        self.assertEqual(c['minimum_adjustment_mm'], F(1, 10000))
        self.assertEqual(c['critical_lower_bound']['kind'], 'UPPER_NONNEGATIVE')
        self.assertEqual(c['rate_marginals'][0]['minimum_rate_mm_cycle'], 0)

    def test_03_nonaffine_spike(self):
        c, _ = solve([block('a', [0, 2, 0])])
        self.assertEqual(c['minimum_adjustment_mm'], F(1, 10000))

    def test_04_equal_load_sharing_can_cost(self):
        bs = [block('a', [0, 1, 2]), block('b', [0, 3, 6])]
        loose, _ = solve(bs)
        shared, _ = solve(bs, 'gamma')
        self.assertEqual(loose['minimum_adjustment_mm'], 0)
        self.assertEqual(shared['minimum_adjustment_mm'], F(1, 10000))

    def test_05_load_order_can_cost(self):
        bs = [block('a', [0, 3, 6], F(1)), block('b', [0, 1, 2], F(2))]
        loose, _ = solve(bs, 'gamma')
        ordered, _ = solve(bs, 'gamma', 'gamma')
        self.assertEqual(loose['minimum_adjustment_mm'], 0)
        self.assertEqual(ordered['minimum_adjustment_mm'], F(1, 10000))

    def test_06_cross_record_sharing_can_cost(self):
        bs = [block('a', [0, 1, 2]), block('b', [0, 3, 6], record_id='B')]
        loose, _ = solve(bs, 'record_gamma')
        shared, _ = solve(bs, 'gamma')
        self.assertEqual(loose['minimum_adjustment_mm'], 0)
        self.assertEqual(shared['minimum_adjustment_mm'], F(1, 10000))

    def test_07_null_extra_allowance_retained(self):
        bs = [block('a', [0, 1, 2]), block('b', [100, 101, 102])]
        c, _ = solve(bs, 'gamma', 'gamma')
        self.assertEqual(c['minimum_adjustment_mm'], 0)

    def test_08_negative_coordinates_are_kept(self):
        c, _ = solve([block('a', [-3, -2, -1])])
        self.assertEqual(c['witnesses'][0]['blocks'][0]['intercept_mm'], F(-3, 10000))

    def test_09_coordinate_translation_invariance(self):
        a, _ = solve([block('a', [0, 2, 1, 5])])
        b, _ = solve([block('a', [1000, 1002, 1001, 1005])])
        self.assertEqual(a['minimum_adjustment_mm'], b['minimum_adjustment_mm'])
        self.assertEqual(a['rate_marginals'], b['rate_marginals'])

    def test_10_cycle_origin_invariance(self):
        a, _ = solve([block('a', [0, 2, 1, 5])])
        b, _ = solve([block('a', [0, 2, 1, 5], cycles=[100, 101, 102, 103])])
        self.assertEqual(a['minimum_adjustment_mm'], b['minimum_adjustment_mm'])
        self.assertEqual(a['rate_marginals'], b['rate_marginals'])

    def test_11_cycle_scale_changes_rates_not_error(self):
        a, _ = solve([block('a', [0, 1, 2])])
        b, _ = solve([block('a', [0, 1, 2], cycles=[0, 2, 4])])
        self.assertEqual(a['minimum_adjustment_mm'], b['minimum_adjustment_mm'])
        self.assertEqual(a['rate_marginals'][0]['minimum_rate_mm_cycle'], 2 * b['rate_marginals'][0]['minimum_rate_mm_cycle'])

    def test_12_sharp_slack_marginals(self):
        c, _ = solve([block('a', [0, 2, 0]), block('b', [0, 1, 2])])
        self.assertEqual(c['rate_marginals'][1]['minimum_rate_mm_cycle'], 0)
        self.assertEqual(c['rate_marginals'][1]['maximum_rate_mm_cycle'], F(2, 10000))

    def test_13_record_order_does_not_couple_records(self):
        bs = [block('a', [0, 3, 6], F(1)), block('b', [0, 1, 2], F(2), 'B')]
        c, _ = solve(bs, 'record_gamma', 'record_gamma')
        d, _ = solve(bs, 'gamma', 'gamma')
        self.assertEqual(c['minimum_adjustment_mm'], 0)
        self.assertGreater(d['minimum_adjustment_mm'], 0)

    def test_14_collinear_hull_all_source_containment(self):
        b = block('a', [0, 1, 2, 3])
        self.assertEqual(kernel.hull(b['points']), [0, 3])
        self.assertEqual(audit.check_hull(b, [0, 3]), 4)

    def test_15_missing_hull_vertex_refused(self):
        b = block('a', [0, 3, 0, 1, 0])
        audit.check_hull(b, kernel.hull(b['points']))
        with self.assertRaises(AssertionError):
            audit.check_hull(b, [0, 4])

    def test_16_singleton_scope_refused(self):
        with self.assertRaises(AssertionError):
            kernel.hull(block('a', [1])['points'])

    def test_17_envelope_parallel_lines_and_ties(self):
        env = kernel.envelope([(F(-2), F(2), None), (F(-1), F(0), None), (F(0), F(-2), None), (F(-2), F(1), None)])
        self.assertEqual(kernel.active(env, F(0))[:2], (F(-2), F(2)))
        self.assertEqual(kernel.active(env, F(3))[:2], (F(0), F(-2)))

    def test_18_source_decimal_sign_and_zeros(self):
        self.assertEqual(audit.decimal('-0.003100'), F(-31, 10000))
        self.assertEqual(audit.decimal('+001.20'), F(6, 5))

    def test_19_false_global_optimum_refused(self):
        bs = [block('a', [0, 2, 0])]
        c, spec = solve(bs)
        c = record.pack(c)
        c['minimum_adjustment_mm'] = '0'
        with self.assertRaises(AssertionError):
            audit.check_case(c, spec, bs, P['screens_mm'])

    def test_20_false_sharp_rate_bound_refused(self):
        bs = [block('a', [0, 2, 0]), block('b', [0, 1, 2])]
        c, spec = solve(bs)
        c = record.pack(c)
        c['rate_marginals'][1]['maximum_rate_mm_cycle'] = '1'
        with self.assertRaises(AssertionError):
            audit.check_case(c, spec, bs, P['screens_mm'])

    def test_21_false_intercept_refused(self):
        bs = [block('a', [0, 2, 0])]
        c, spec = solve(bs)
        c = record.pack(c)
        c['witnesses'][0]['blocks'][0]['intercept_mm'] = '1'
        with self.assertRaises(AssertionError):
            audit.check_case(c, spec, bs, P['screens_mm'])

    def test_22_missing_order_refused(self):
        bs = [block('a', [0, 3, 6], F(1)), block('b', [0, 1, 2], F(2))]
        c, spec = solve(bs, 'gamma', 'gamma')
        c = record.pack(c)
        c['order'].pop()
        with self.assertRaises(AssertionError):
            audit.check_case(c, spec, bs, P['screens_mm'])

    def test_23_source_pair_membership_refused(self):
        bs = [block('a', [0, 3, 6]), block('b', [0, 1, 2])]
        c, spec = solve(bs, 'gamma')
        c = record.pack(c)
        c['critical_lower_bound']['upper_source']['last_row'] = 99
        with self.assertRaises(AssertionError):
            audit.check_case(c, spec, bs, P['screens_mm'])

    def test_24_physical_and_continuity_claims_excluded(self):
        self.assertIs(P['limits']['physical_material_law_identified'], False)
        self.assertIs(P['limits']['continuity_between_blocks_enforced'], False)
        self.assertIs(P['limits']['coordinate_or_clock_error_calibrated'], False)
        self.assertEqual(P['limits']['new_specimen_failure_labels'], 0)


if __name__ == '__main__':
    unittest.main()
