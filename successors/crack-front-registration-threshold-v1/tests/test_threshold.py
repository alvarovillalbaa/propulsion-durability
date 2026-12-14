from fractions import Fraction as Q
import unittest

from run_threshold import bounds, zero_probe
from threshold import solve_zero_pivots


class ThresholdTests(unittest.TestCase):
    def test_fixed_zero_graph_excludes_a_peak_with_common_bow(self):
        intervals = [(Q(i), Q(i)) for i in (0, 3, 0)]
        witness, cycles = solve_zero_pivots(intervals, [Q(i) for i in range(3)], Q(1), Q(4), Q(0))
        self.assertIsNone(witness)
        self.assertEqual(len(cycles), 3)
        self.assertTrue(all(cycles))
        witness, _ = solve_zero_pivots(intervals, [Q(i) for i in range(3)], Q(1), Q(4), Q(3))
        self.assertIsNotNone(witness)

    def test_relaxed_center_cover_can_require_bisection(self):
        def evaluate(left, right, *, witness):
            return None if witness or right - left > 1 else [["test-cycle"]]
        result = zero_probe(Q(1), 2, (Q(0),), evaluate)
        self.assertEqual(result["status"], "excluded")
        self.assertEqual([c["center_domain_mm"] for c in result["cover"]], [[-1, 0], [0, 1]])

    def test_bisection_stays_strictly_below_a_feasible_threshold(self):
        target = Q(1, 3)
        result = bounds(lambda x: {"status": "excluded" if x < target else "feasible"}, Q(1), Q(1, 128), 12)
        self.assertTrue(result["within_tolerance"])
        self.assertLess(result["lower"], target)
        self.assertGreaterEqual(result["upper"], target)

    def test_indeterminate_midpoint_can_use_the_two_around_it(self):
        def probe(x):
            return {"status": "excluded" if x < Q(1, 2) else "feasible" if x > Q(1, 2) else "indeterminate"}
        result = bounds(probe, Q(1), Q(1, 16), 8)
        self.assertLess(result["lower"], Q(1, 2))
        self.assertGreater(result["upper"], Q(1, 2))
        self.assertTrue(result["within_tolerance"])
