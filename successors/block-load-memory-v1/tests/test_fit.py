from fractions import Fraction as Q
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fit import Moments, coefficients, feature, statistics


class MemoryFitTests(unittest.TestCase):
    def test_taper_is_integral_of_a_nonnegative_early_rate(self):
        previous, current = Q(3, 4), Q(1, 4)
        self.assertEqual(feature(0, previous, current, 'downstep', 20), 0)
        self.assertEqual(feature(10, previous, current, 'downstep', 20), Q(15, 4))
        self.assertEqual(feature(20, previous, current, 'downstep', 20), 5)
        self.assertEqual(feature(30, previous, current, 'downstep', 20), 5)
        self.assertEqual(feature(10, previous, current, 'upstep', 20), 0)

    def test_known_slopes_and_interaction_recovered_across_blocks(self):
        blocks = []
        for previous, load, rate, times in [(Q(3, 4), Q(1, 4), 2, [5, 10, 20]),
                                            (Q(1, 8), Q(1, 4), 2, [5, 10]),
                                            (Q(3, 4), Q(1, 2), 3, [5, 15, 25])]:
            points = [(t, rate*t+4*feature(t, previous, load, 'downstep', 20)) for t in times]
            blocks.append((previous, SimpleNamespace(load=load, points=points)))
        self.assertEqual(coefficients(statistics(blocks, 'downstep', 20)),
                         (4, {Q(1, 4): 2, Q(1, 2): 3}))

    def test_profile_switches_to_steady_rate_boundary(self):
        totals = {Q(1): Moments(*map(Q, (2, 1, 1, 1, 3)))}
        self.assertEqual(coefficients(totals), (3, {Q(1): 0}))

    def test_flat_profile_chooses_the_smallest_optimal_interaction(self):
        totals = {Q(1): Moments(*map(Q, (2, 2, 2, 4, 4)))}
        self.assertEqual(coefficients(totals), (0, {Q(1): 2}))


if __name__ == '__main__':
    unittest.main()
