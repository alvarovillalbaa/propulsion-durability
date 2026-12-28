from fractions import Fraction as Q
from itertools import combinations
from types import SimpleNamespace
import unittest

from defect import active_defect, minimize
from intervals import check_offsets, interval
from run import HERE, bind, load


def toy(xs, ys):
    return SimpleNamespace(positions=tuple(map(Q, xs)), extension=tuple(map(Q, ys)))


class TubeTests(unittest.TestCase):
    def test_active_scans_match_every_pair(self):
        curve = toy([0, 1, 2, 5, 9], [1, 3, 1, 0, 4])
        points = list(zip(curve.positions, curve.extension))
        for slope in map(Q, ("0", "1/3", "1/2", "1", "2", "3")):
            scores = [(Q(0), Q(0))]
            scores += [(abs(v - w) - slope * (y - x), y - x)
                       for (x, v), (y, w) in combinations(points, 2)]
            peak = max(a for a, _ in scores)
            spans = [d for a, d in scores if a == peak]
            self.assertEqual(active_defect(curve, slope), (peak, min(spans), max(spans)))

    def test_continuous_minimum_with_both_active_slopes(self):
        # A small narrow excursion competes with the much longer width trend.
        curve = toy([0, 1, 10], [0, 2, 5])
        best, lower, _ = minimize([curve], Q(4), Q(2))
        self.assertEqual(best.slope, Q(1, 3))
        self.assertEqual(best.radius, Q(5, 6))
        self.assertEqual(best.width, lower)
        self.assertLessEqual(best.left_gradient, 0)
        self.assertGreaterEqual(best.right_gradient, 0)

    def test_zero_slope_and_strict_sparse_contradiction(self):
        parent, oracle, _, _ = bind(load(HERE / "protocol.json"))
        sites = list(map(Q, (1, 3, 5)))
        readings = list(map(Q, ("0", "1/2", "1")))
        self.assertIsNone(interval(readings, sites, Q(6), Q(0), Q("1/4"), Q(0), parent.bounds))
        fit = interval(readings, sites, Q(6), Q(0), Q("1/4"), Q("1/4"), parent.bounds)
        self.assertEqual(fit, (Q("3/4"), Q("3/4"), False))
        self.assertEqual(check_offsets(readings, sites, Q(6), Q(0), Q("1/4"), Q("1/4"), fit, oracle), 8)

    def test_constant_probe_readings_attain_worst_width(self):
        parent, oracle, _, _ = bind(load(HERE / "protocol.json"))
        sites = list(map(Q, (1, 3, 5)))
        m = [Q(10)] * 3
        fit = interval(m, sites, Q(6), Q("1/4"), Q("1/2"), Q("1/4"), parent.bounds)
        self.assertEqual(fit[1] - fit[0], Q("7/4"))
        self.assertTrue(fit[2])
        self.assertEqual(check_offsets(m, sites, Q(6), Q("1/4"), Q("1/2"), Q("1/4"), fit, oracle), 8)
