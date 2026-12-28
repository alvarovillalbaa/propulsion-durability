from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_refinement import bound, center, support


class Triangle:
    positions = (Q(-2), Q(0), Q(2))

    def at(self, y):
        return 2 - abs(y)


class RefinementTest(unittest.TestCase):
    def test_signed_scale_bounds(self):
        radius = bound(Q(3, 4), (Q(1, 8), Q(-1, 4)))
        self.assertEqual(radius, Q(5, 11))
        self.assertEqual(radius, Q(3, 4) + (1 - radius) / 8 - (1 + radius) / 4)
        self.assertEqual(bound(Q(1, 3), (Q(-1, 2), Q(0))), 0)

    def test_inside_knot_affects_shift_bound(self):
        strip = (Q(-1), Q(1))
        box = [(Q(-1), Q(1)), (Q(0), Q(0))]
        proof = {"point": {"r": "1/2"}, "dual": [["r:max", "1"], ["s0:1", "1"],
                                                 ["s1:-1", "1"], ["p:0:1:0:1", "1"]]}
        radius, minima = support((Triangle(), Triangle()), strip, box, proof)
        self.assertEqual(center(box), (0, 0))
        self.assertEqual(minima, [0, 0])
        self.assertEqual(radius, Q(1, 2))

    def test_fixed_translation_recovers_active_dual_radius(self):
        strip = (Q(-1), Q(1))
        box = [(Q(0), Q(0)), (Q(0), Q(0))]
        proof = {"point": {"r": "1/2"}, "dual": [["r:max", "1"], ["s0:-1", "1"],
                                                 ["s1:1", "1"], ["p:0:1:0:-1", "1"]]}
        radius, minima = support((Triangle(), Triangle()), strip, box, proof)
        self.assertEqual(minima, [0, 0])
        self.assertEqual(radius, Q(1, 2))
