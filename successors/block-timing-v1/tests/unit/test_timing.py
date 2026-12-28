from fractions import Fraction as F
import itertools
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import audit
import kernel

CAPS = {'states_per_record': 250000, 'edges_per_record': 5000000}


def paths(boxes, lengths, delta):
    return [list(p) for p in itertools.product(*(range(a, b + 1) for a, b in boxes))
        if all(0 < y - x and abs(y - x - n) <= delta for x, y, n in zip(p, p[1:], lengths))]


def fixture():
    plan = [[1, '0.3', '1', 10], [2, '0.6', '1', 10], [3, '0.4', '1', 10]]
    rows = [(n, F(plan[b - 1][1]), b, F(-1), F(0), F(0)) for b, ns in [(1, [0, 5]), (2, [15, 20]), (3, [30, 35])] for n in ns]
    return rows, plan


class TimingControls(unittest.TestCase):
    def test_zero_budget_with_unknown_offset(self):
        self.assertEqual(kernel.minimum([[10, 19], [20, 29]], [10])[0], 0)

    def test_required_integer_departure(self):
        self.assertEqual(kernel.minimum([[10, 10], [22, 22]], [10])[0], 2)

    def test_departures_accumulate(self):
        self.assertEqual(kernel.minimum([[10, 10], [21, 21], [32, 32]], [10, 10])[0], 1)

    def test_nonadjacent_ceiling(self):
        boxes = [[0, 0], [10, 20], [31, 31]]
        self.assertEqual(kernel.minimum(boxes, [10, 10])[0], 6)
        self.assertEqual(audit.pair_oracle(boxes, [10, 20, 30])[0], 6)

    def test_fixed_boundary_refusal(self):
        self.assertFalse(kernel.reach([[10, 12], [20, 22]], [10], 0, fixed_boundary=(0, 100))['feasible'])

    def test_fixed_edge_refusal(self):
        self.assertFalse(kernel.reach([[10, 12], [20, 22]], [10], 0, fixed_edge=(0, 11))['feasible'])

    def test_global_marginal_coupling(self):
        self.assertEqual(kernel.margins([[10, 15], [20, 22]], [10], 0)[2], [[10, 12], [20, 22]])

    def test_exact_signed_objective(self):
        w, c = kernel.objective([F(1, 4), F(1, 2), F(3, 4)], 0, 30)
        self.assertEqual(kernel.functional(w, c, [10, 20]), '15')

    def test_dynamic_program_against_enumeration(self):
        boxes, lengths, weights = [[10, 12], [20, 22], [30, 32]], [10, 10], [3, -5, 2]
        domain = paths(boxes, lengths, 1)
        values = [sum(w * x for w, x in zip(weights, p)) for p in domain]
        d = kernel.optimize(boxes, lengths, 1, weights, 7, CAPS)
        self.assertEqual([F(x['weighted_gamma_cycles']) for x in d['extrema']], [F(7 + min(values), 1000), F(7 + max(values), 1000)])

    def test_reverse_optimizer_agrees(self):
        boxes, lengths, weights = [[10, 12], [20, 22]], [10], [-2, 3]
        d = kernel.optimize(boxes, lengths, 1, weights, 0, CAPS)
        r, _ = audit.reverse_graph(boxes, lengths, 1, weights)
        self.assertEqual([F(x['weighted_gamma_cycles']) for x in d['extrema']],
            [F(min(x[0] for x in r[0].values()), 1000), F(max(x[1] for x in r[0].values()), 1000)])

    def test_tied_optima_still_carry_full_paths(self):
        d = kernel.optimize([[10, 12], [20, 22]], [10], 1, [0, 0], 0, CAPS)
        for q in d['extrema']:
            audit.path_ok(q['boundary_path'], [[10, 12], [20, 22]], [10], 1)
            self.assertEqual(q['weighted_gamma_cycles'], '0')

    def test_state_cap_is_unresolved(self):
        d = kernel.optimize([[10, 12], [20, 22]], [10], 1, [0, 0], 0, {**CAPS, 'states_per_record': 1})
        self.assertEqual(d['status'], 'UNRESOLVED_STATE_CAP')

    def test_edge_cap_is_unresolved(self):
        d = kernel.optimize([[10, 12], [20, 22]], [10], 1, [0, 0], 0, {**CAPS, 'edges_per_record': 1})
        self.assertEqual(d['status'], 'UNRESOLVED_EDGE_CAP')

    def test_outer_duration_unknown(self):
        rows, plan = fixture()
        d = kernel.analyze(rows, plan, CAPS)
        self.assertIsNone(d['physical_full_start_end_cycles'])
        self.assertEqual([q['partial_observed_window'] for q in d['sharp_observed_window_occupancy']], [True, False, True])

    def test_occupancy_endpoints_against_complete_domain(self):
        rows, plan = fixture()
        d = kernel.analyze(rows, plan, CAPS)
        boxes = [[5, 14], [20, 29]]
        domain = paths(boxes, [10], 0)
        for j, q in enumerate(d['sharp_observed_window_occupancy']):
            values = [([*p, 35][j] - [0, *p][j]) for p in domain]
            self.assertEqual(q['observed_window_cycles_bounds'], [min(values), max(values)])

    def test_absent_future_plan_not_attained(self):
        rows, plan = fixture()
        plan += [[4, '0.2', '1', 20]]
        d = kernel.analyze(rows, plan, CAPS)
        self.assertEqual(d['plan_slots'][-1]['status'], 'ABSENT_IN_ADMITTED_FILE')
        self.assertEqual(len(d['sharp_observed_window_occupancy']), 3)

    def test_signed_source_columns_preserved(self):
        rows = audit.parse(b'a;b;c;d;e;f;\n10 0.3 1 -0.1 -0.2 -0.3\n')
        self.assertEqual(rows[0][3:], (F('-0.1'), F('-0.2'), F('-0.3')))

    def test_fractional_cycle_refused(self):
        with self.assertRaises(AssertionError):
            audit.parse(b'a;b;c;d;e;f;\n10.5 0.3 1 0 0 0\n')

    def test_unknown_numeric_cell_refused(self):
        with self.assertRaises(AssertionError):
            audit.parse(b'a;b;c;d;e;f;\n10 0.3 1 0 0 nan\n')

    def test_pair_oracle_and_marginals_exhaustive(self):
        for offsets in itertools.product(range(3), repeat=3):
            boxes = [[10 * j + s, 10 * j + s + 2] for j, s in enumerate(offsets)]
            delta, _ = kernel.minimum(boxes, [10, 10])
            expected, _, margins = audit.pair_oracle(boxes, [10, 20, 30])
            self.assertEqual(delta, expected)
            domain = paths(boxes, [10, 10], delta)
            self.assertEqual(margins, [[min(p[j] for p in domain), max(p[j] for p in domain)] for j in range(3)])


if __name__ == '__main__':
    unittest.main()
