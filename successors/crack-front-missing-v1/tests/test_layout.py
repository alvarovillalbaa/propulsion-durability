from fractions import Fraction as Q
from itertools import combinations, pairwise
import unittest

from audit import chain_bound
from layout import cover, solve


class LayoutTests(unittest.TestCase):
    def test_minimum_spacing_separates_six_from_seven(self):
        for n, expected in ((6, Q(25)), (7, Q(145, 6))):
            sites, radius, _, _ = solve(n, 1, Q(145), Q(5), Q(1), Q(1))
            self.assertEqual(radius, expected)
            self.assertEqual(max(cover(keep, 145, Q(1), Q(1)) for keep in combinations(sites, n - 1)), radius)
            self.assertTrue(all(b - a >= 5 for a, b in pairwise(sites)))

    def test_two_losses_and_tight_cycle(self):
        for n, expected in ((10, Q(25)), (11, Q(145, 6))):
            _, radius, path, _ = solve(n, 2, Q(145), Q(5), Q(1), Q(1))
            self.assertEqual(radius, expected)
            self.assertEqual(sum(edge.constant + edge.coefficient * radius for edge in path), 0)

    def test_asymmetric_small_layout_matches_independent_bound(self):
        sites, radius, _, _ = solve(4, 1, Q(13), Q(2), Q(1), Q(2))
        self.assertEqual(radius, 5)
        self.assertEqual(radius, chain_bound(Q(13), Q(2), 4, 1, Q(1), Q(2)))
        self.assertEqual(max(cover(kept, 13, Q(1), Q(2)) for kept in combinations(sites, 3)), 5)

    def test_exhaustive_integer_positions_cannot_improve(self):
        radius = solve(3, 1, Q(12), Q(1), Q(1), Q(1))[1]
        benchmark = min(max(cover(kept, 12, Q(1), Q(1)) for kept in combinations(sites, 2))
                        for sites in combinations(range(13), 3))
        self.assertEqual(radius, benchmark)

    def test_reject_impossible_placement(self):
        with self.assertRaises(ValueError):
            solve(7, 2, Q(12), Q(3), Q(1), Q(1))
