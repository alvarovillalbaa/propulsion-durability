from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.with_name('benchmark-crack-front-v1'))]

from fronts import absolute_area
from sparse import branch_audit, paired_bounds, paired_segment, restore


class SparseTests(unittest.TestCase):
    def test_probe_corrections_and_clamped_ends(self):
        grid = tuple(map(Q, range(7)))
        donor = tuple(map(Q, (3, 5, 7, 2, 9, 4, 1)))
        stations = (Q(1), Q(3), Q(5))
        result = restore(grid, donor, stations, (Q(5), Q(2), Q(4)), (Q(6), Q(4), Q(3)))
        self.assertEqual(result['center_shift'], [5, 7, 9, 4, 11, 6, 3])
        self.assertEqual(result['three_linear'], [6, 6, 5, 4, Q(7, 2), 3, 3])
        self.assertEqual(result['three_corrected'], [4, 6, Q(17, 2), 4, Q(19, 2), 3, 0])

    def test_exact_crossing_of_paired_residuals(self):
        lo, hi = paired_segment(Q(-1), Q(1), Q(0), Q(0), Q(1), Q(1, 4), absolute_area)
        self.assertEqual((lo, hi), (Q(1, 16), Q(1, 2)))
        self.assertEqual((lo, hi), branch_audit(Q(-1), Q(1), Q(0), Q(0), Q(1), Q(1, 4)))

    def test_shared_probe_witnesses_inside_bound(self):
        grid = (Q(0), Q(1), Q(2))
        a, b = (Q(-1), Q(1, 5), Q(3)), (Q(1), Q(-2, 5), Q(2))
        r = Q(1, 4)
        pair, checks = paired_bounds(grid, a, b, r, 10**9, absolute_area)
        self.assertGreater(checks, 0)
        for errors in product((-r, Q(0), r), repeat=3):
            x, y = ([j + k for j, k in zip(side, errors, strict=True)] for side in (a, b))
            delta = sum(absolute_area(i, j, Q(1)) - absolute_area(k, m, Q(1))
                        for i, j, k, m in zip(x, x[1:], y, y[1:])) / 2
            self.assertLessEqual(pair[0], delta)
            self.assertLessEqual(delta, pair[1])


if __name__ == '__main__':
    unittest.main()
