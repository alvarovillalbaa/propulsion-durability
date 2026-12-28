from fractions import Fraction as Q
from itertools import combinations, product
from types import SimpleNamespace
import unittest

from check_directional import check_corners, check_frontier, independent_band
from directional import defect, fit, frontier, optimal_layout, peak_interval


def curve(xs, ys):
    return SimpleNamespace(positions=tuple(map(Q, xs)), extension=tuple(map(Q, ys)))


class DirectionalTest(unittest.TestCase):
    def test_frontier_matches_finite_pair_envelope(self):
        cases = [curve((0, 2, 5, 8, 10), (0, 3, 0, 4, 8)),
                 curve((0, 1, 7, 8), (1, 0, 6, 4))]
        for sign in (1, -1):
            knots = frontier(cases, sign)
            self.assertEqual(check_frontier(knots, cases, sign), len(knots))
            for k in range(17):
                slope = Q(k, 8)
                choices = [(Q(0), Q(0))]
                for c in cases:
                    choices.extend((sign * (b - a) - slope * (y - x), y - x)
                                   for (x, a), (y, b) in combinations(zip(c.positions, c.extension), 2))
                top = max(v for v, _ in choices)
                spans = [d for v, d in choices if v == top]
                self.assertEqual(defect(cases, sign, slope), (top, min(spans), max(spans)))

    def test_uniform_bin_offset_and_zero_direction(self):
        cases = [curve((0, 3, 8), (0, 3, 0))]
        (width, t, p, m), _ = fit(frontier(cases, 1), frontier(cases, -1), Q(8), 3)
        self.assertEqual((width, t, p, m), (Q(1), Q(0), Q(1), Q(3, 5)))
        self.assertEqual(optimal_layout(p, m, Q(8), 3), (Q(5, 3), Q(13, 3), Q(7)))
        self.assertEqual(optimal_layout(Q(1), Q(0), Q(8), 3), (Q(8, 3), Q(16, 3), Q(8)))
        self.assertEqual(optimal_layout(Q(0), Q(1), Q(8), 3), (Q(0), Q(8, 3), Q(16, 3)))

    def test_archived_score_geometry_and_perturbations(self):
        sites = tuple(map(Q, (1, 3, 5)))
        args = sites, Q(6), Q(2), Q(1), Q(1), Q(1, 4)
        for readings in product(map(Q, (-2, 0, 2)), repeat=3):
            fit = peak_interval(readings, *args)
            band = independent_band(readings, *args)
            self.assertEqual(fit[:2] if fit else None, band)
            self.assertEqual(check_corners(readings, *args, fit), 8 if fit else 0)
