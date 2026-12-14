from fractions import Fraction as Q
import unittest

from graph import Edge, minimum_parameter, solve_pivots


class DriftTests(unittest.TestCase):
    def test_exact_positive_cycle_bound(self):
        edges = [Edge("a", 0, 1, Q(4), Q(2)), Edge("b", 1, 0, Q(-1))]
        minimum, witness, cycle = minimum_parameter(edges, 2)
        self.assertEqual(minimum, Q(3, 2))
        self.assertEqual(set(cycle), {"a", "b"})
        self.assertEqual(witness[1] - witness[0], 1)

    def test_permanent_conflict(self):
        edges = [Edge("a", 0, 1, Q(4)), Edge("b", 1, 0, Q(-1))]
        self.assertEqual(minimum_parameter(edges, 2)[:2], (None, None))

    def test_chronology_and_inverse_with_nonuniform_intervals(self):
        intervals = [(Q(0), Q(0)), (Q(2), Q(2)), (Q(0), Q(0))]
        positions = [Q(0), Q(2), Q(3)]
        limits = (intervals, positions, Q(1), Q(1, 2))
        self.assertEqual(solve_pivots(*limits, drift=Q(0))["minimum"], 1)
        self.assertEqual(solve_pivots(*limits, drift=Q(1, 4))["minimum"], Q(3, 4))
        self.assertEqual(solve_pivots(*limits, rate=Q(3, 4))["minimum"], Q(1, 4))
        self.assertEqual(solve_pivots(*limits)["minimum"], Q(1, 2))
        self.assertIsNone(solve_pivots(*limits, rate=Q(1, 4))["minimum"])

    def test_early_decrease_followed_by_increase_is_not_a_reversal(self):
        intervals = [(Q(2), Q(2)), (Q(0), Q(0)), (Q(2), Q(2))]
        result = solve_pivots(intervals, [Q(0), Q(1), Q(2)], Q(1), Q(0), drift=Q(0))
        self.assertEqual(result["minimum"], 0)
        self.assertEqual(result["attaining_pivot"], 1)
