from fractions import Fraction as Q
import unittest

from audit import domain_kernel
from curvature import chains, history_bound, pair_record, threshold


def fixture(intervals):
    return [((Q(lo), Q(-5)), (Q(hi), Q(5))) for lo, hi in intervals]


class CurvatureBounds(unittest.TestCase):
    def test_centered_band_kernel(self):
        edges = list(map(Q, ("5", "155/4", "425/4", "140")))
        self.assertEqual(domain_kernel(edges), Q(135**3, 32))

    def test_all_pivots_preserved_at_sharp_threshold(self):
        result = history_bound([0, 1, 2], fixture([(0, 0), (4, 4), (0, 0)]),
                               "no_outer_then_center", Q(4))
        self.assertEqual([branch["bow_mm"] for branch in result["trials"]], [Q(2)]*3)
        self.assertEqual(result["selected"]["pivot_cycle"], 0)
        self.assertEqual([row["corrected_contrast_mm2"] for row in result["witness"]], [-2, 2, 2])
        self.assertEqual([row["axial_second_derivative_per_mm"] for row in result["witness"]], [-1, -1, 1])

    def test_later_center_then_outer_requires_zero_bow(self):
        result = history_bound([10, 20, 30], fixture([(2, 2), (0, 0), (3, 3)]),
                               "no_outer_then_center", Q(6))
        self.assertEqual(result["selected"], {"pivot_cycle": 20, "bow_mm": Q(0), "conflict_cycles": None})

    def test_two_single_sign_controls(self):
        boxes = [(Q(0), Q(1)), (Q(5), Q(6)), (Q(2), Q(3))]
        self.assertEqual(threshold(boxes, chains(3, "no_center_dominance"), Q(4)), (Q(1), (1, 2)))
        self.assertEqual(threshold(boxes, chains(3, "no_outer_dominance"), Q(4)), (Q(2), (1, 0)))

    def test_equality_erases_strict_pair_sign(self):
        result = pair_record([0, 1], fixture([(-2, -1), (1, 3)]), 0, 1, Q(4), [Q(0), Q(1)])
        self.assertEqual(result["erase_strict_sign_at_bow_mm"], Q(1))
        self.assertEqual(result["budgets"]["0"]["sign"], "outer")
        self.assertEqual(result["budgets"]["1"], {"interval_mm2": [Q(0), Q(7)], "sign": "unresolved"})
