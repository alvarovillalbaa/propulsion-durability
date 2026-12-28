from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_speed
from speed import extend_extremizer, first_possible, pair_extrema, valley


class Front:
    knots = [Q(-5), Q(5)]

    def __init__(self, base):
        self.base = Q(base)

    def at(self, shift):
        return self.base + shift

    def piece(self, _):
        return Q(0), Q(1), self.base


class SpeedTests(unittest.TestCase):
    def test_two_directions_separate_increase_from_decrease(self):
        cards = pair_extrema((Front(4), Front(3)), Q(5), Q(1))
        self.assertEqual(cards["increasing"][1][0], 0)
        self.assertEqual(cards["decreasing"][1][0], -1)

    def test_bisection_keeps_a_strictly_negative_lower_cap(self):
        def probe(travel):
            return pair_extrema((Front(4), Front(3)), Q(5), travel)

        low, left, high, right = first_possible(probe, Q(0), Q(2), Q(1, 1024))
        self.assertEqual(high, 1)
        self.assertLess(low, 1)
        self.assertLess(max(x[1][0] for x in left.values()), 0)
        self.assertEqual(max(x[1][0] for x in right.values()), 0)

    def test_critical_pair_extension_reuses_every_image(self):
        fronts = [Front(x) for x in (3, 1, 4, 3, 6)]
        days = list(map(Q, (0, 10, 20, 60, 80)))
        endpoints = pair_extrema(tuple(fronts[2:4]), Q(5), Q(1))
        witness = extend_extremizer(fronts, days, 2, 3, endpoints, 100)
        self.assertEqual(witness["pivot"], 1)
        self.assertEqual(witness["absolute_variation_mm"], 1)
        self.assertEqual(witness["peak_rate_mm_per_cycle_unit"], Q(5, 2))

    def test_reversal_in_contrast_excludes_a_valley(self):
        self.assertIsNone(valley([Front(1), Front(4), Front(2)], list(map(Q, (0, 1, 2))), [Q(0)]*3, 100))
