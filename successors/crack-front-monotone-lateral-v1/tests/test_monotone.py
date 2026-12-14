from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_monotone
from monotone import enclose, pivot_requirements, projected_travel, segment_path


class LinearFront:
    knots = [Q(-5), Q(5)]

    def __init__(self, intercept):
        self.intercept = Q(intercept)

    def at(self, shift):
        return self.intercept + shift

    def piece(self, _):
        return Q(0), Q(1), self.intercept


class MonotoneTests(unittest.TestCase):
    def test_pair_travel_obeys_both_caps(self):
        self.assertEqual(projected_travel(Q(10), Q(1), Q(100), "2"), Q(1, 5))
        self.assertEqual(projected_travel(Q(10), Q(4), Q(100), "100"), Q(10))
        self.assertEqual(projected_travel(Q(10), Q(1), Q(100), "unbounded"), Q(10))

    def test_pair_extension_uses_chronology_instead_of_image_index(self):
        path = segment_path(list(map(Q, (0, 1, 3, 6, 10))), 1, 3, Q(4), Q(-1))
        self.assertEqual(path, (Q(4), Q(4), Q(2), Q(-1), Q(-1)))

    def test_absolute_bow_rejects_nonadjacent_signed_difference(self):
        cards = [{"indices": [0, 2], "extrema_mm2_and_shifts": [(Q(9), 0, 0), (Q(10), 0, 0)]}]
        values = pivot_requirements(cards, [Q(0), Q(1), Q(2)], Q(1), Q(4))
        self.assertEqual(values, [Q(0), Q(0), None])

    def test_pair_motion_can_remove_a_contrast_drop_at_zero_bow_drift(self):
        fronts = [LinearFront(1), LinearFront(3), LinearFront(2)]
        result = enclose(fronts, [Q(0), Q(1), Q(2)], Q(5), Q(1), "2", "increasing", Q(1), Q(4), [Q(0)] * 3)
        self.assertTrue(result["exact"])
        self.assertEqual(result["upper"], Q(0))
        self.assertEqual(result["witness"]["shifts_mm"][2] - result["witness"]["shifts_mm"][1], Q(1))
