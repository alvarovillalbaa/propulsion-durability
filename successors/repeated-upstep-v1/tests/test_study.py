from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from independent import check_closest, exact_bounds
from study import interpolate, minimax, parse_points, reading_interval


class UpstepTests(unittest.TestCase):
    def test_parse_straight_lines_without_accepting_cubic_commands(self):
        self.assertEqual(parse_points('M 0 0 L 1 -1.4e-3 L 3 2'), [(0, 0), (1, Q('-0.0014')), (3, 2)])
        self.assertEqual(parse_points('M 0 0 C 1 2 3 4 5 6'), [])

    def test_enclosing_nonmonotone_trace_uses_interior_vertices(self):
        trace = [(Q(0), Q(0)), (Q(3), Q(5)), (Q(9), Q(2)), (Q(14), Q(8))]
        self.assertEqual(interpolate(trace, 6), Q(7, 2))
        self.assertEqual(reading_interval(trace, 5, 3, Q(1, 10)), (Q(12, 5), Q(51, 10)))
        self.assertEqual(exact_bounds(trace, 2, 8), (Q(5, 2), 5))

    def test_common_prediction_attains_half_gap(self):
        intervals = [(Q(1), Q(2)), (Q(2), Q(4)), (Q(5), Q(6))]
        claim = minimax(intervals)
        check_closest(intervals, claim)
        self.assertEqual(claim['minimum_worst_mm'], Q(3, 2))
        self.assertEqual(claim['common_prediction_mm'], Q(7, 2))

    def test_intersection_allows_a_common_prediction(self):
        intervals = [(Q(0), Q(2)), (Q(1), Q(3))]
        claim = minimax(intervals)
        check_closest(intervals, claim)
        self.assertEqual(claim['minimum_worst_mm'], 0)


if __name__ == '__main__':
    unittest.main()
