from fractions import Fraction as Q
from itertools import combinations, pairwise
import unittest

from faults import explanations, merge, witness


class FaultTests(unittest.TestCase):
    def test_keep_disconnected_feasible_ranges(self):
        self.assertEqual(merge([(0, 2), (2, 4), (6, 7)]), [[0, 4], [6, 7]])

    def test_single_consistent_dropout_marked(self):
        fit = Q(1), Q(1), Q(0), Q(0)
        def scorer(values, sites, width, *fit):
            self.assertEqual(values, [0, 0, 0])
            return Q(0), Q(1), True
        result = explanations([0, 9, 0, 0], [0, 1, 2, 3], 3, fit, scorer)
        self.assertEqual(result, {1: (0, 1)})

    def test_disjoint_violations_reject_any_single_fault(self):
        fit = Q(1), Q(1), Q(0), Q(0)
        self.assertEqual(explanations([0, 10, 0, 10], [0, 1, 2, 3], 3, fit, self.fail), {})

    def test_two_fronts_fit_the_same_report(self):
        sites = list(map(Q, (1, 3, 5, 7, 9, 11)))
        width, fit = Q(12), (Q(2), Q(1), Q(3), Q(1, 4))
        proof = witness(sites, width, fit)
        omitted_a, omitted_b = proof["shared_pair_omitted"]
        observations = proof["readings_mm"]
        low = proof["low_constant_front_mm"]
        high = {x: raw for x, _, raw in proof["high_front_knots_mm"]}
        self.assertTrue(all(abs(value - low) <= fit[-1] for i, value in enumerate(observations) if i != omitted_b))
        self.assertTrue(all(abs(value - high[sites[i]]) <= fit[-1] for i, value in enumerate(observations) if i != omitted_a))
        self.assertEqual(max(high.values()) - low, proof["sharp_hull_width_mm"])

    def test_witness_attains_worst_known_two_loss_bound(self):
        sites = list(map(Q, (1, 3, 5, 7, 9, 11)))
        maximum = max(max(keep[0], 12 - keep[-1], *((b - a) / 2 for a, b in pairwise(keep)))
                      for keep in combinations(sites, 4))
        self.assertEqual(witness(sites, Q(12), (Q(1), Q(1), Q(3), Q(1, 4)))["sharp_hull_width_mm"], maximum + Q(7, 2))
