from fractions import Fraction as Q
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_affine import encode
from affine import Inverse, enclose, projection, shifts, split
from audit_affine import polygons, verify_cover, verify_witness


class LinearFront:
    def __init__(self, intercept, slope=0):
        self.contrast = self
        self.intercept = Q(intercept)
        self.slope = Q(slope)

    def at(self, shift):
        return self.intercept + self.slope * shift

    value = at

    def extrema(self, lo, hi):
        return sorted(((self.at(lo), lo), (self.at(hi), hi)))

    def domain_values(self, lo, hi):
        return [v for v, _ in self.extrema(lo, hi)]


class AffineTests(unittest.TestCase):
    def test_exact_projection_of_clipped_triangle(self):
        root = tuple(map(Q, (-5, 5, 0, 10)))
        for path in ("", "0", "1", "101", "11", "111", "1111"):
            box = root
            for side in path:
                box = split(box)[int(side)]
            corners = projection(box, Q(5))
            vertices = polygons(root, path, Q(5))
            self.assertEqual(corners is None, not vertices)
            if corners is not None:
                for t in (Q(0), Q(1, 6), Q(5, 8), Q(1)):
                    exact = [x + y * t for x, y in vertices]
                    self.assertEqual([v[0] for v in (shifts(p, [t]) for p in corners)], [min(exact), max(exact)])

    def test_direction_uses_actual_cycle_fraction(self):
        pairs = (shifts((Q(-1), Q(2)), fractions) for fractions in (
            [Q(0), Q(1, 4), Q(1)], [Q(1), Q(3, 4), Q(0)]))
        self.assertEqual(list(pairs), [[-1, Q(-1, 2), 1], [1, Q(1, 2), -1]])

    def test_cover_and_realized_drift(self):
        fronts = [LinearFront(0, 1), LinearFront(4), LinearFront(0, -1)]
        fractions = [Q(0), Q(1, 2), Q(1)]
        inverse = Inverse(fronts, [Q(0), Q(1), Q(2)], fractions, Q(2), Q(4), Q(2))
        result = enclose(inverse, Q(4), Q(0), Q(1, 20), 64)
        self.assertEqual(result["lower"], Q(1))
        self.assertTrue(result["within_tolerance"])
        self.assertGreater(result["splits"], 0)
        record = json.loads(encode(result))
        root = tuple(map(Q, (-2, 2, 0, 4)))
        lower, cycles = verify_cover(record["cover"], root, fronts, fractions, [Q(1)] * 2, Q(2), Q(8), record["splits"])
        self.assertEqual(lower, Q(1))
        self.assertGreater(cycles, 0)
        self.assertEqual(verify_witness(record["witness"], root, fronts, fractions, [Q(1)] * 2, Q(2), Q(8)), result["upper"])

    def test_zero_axial_drift_with_flat_contrast(self):
        inverse = Inverse([LinearFront(0)] * 3, [Q(0), Q(1), Q(2)], [Q(0), Q(1, 2), Q(1)], Q(2), Q(4), Q(2))
        result = enclose(inverse, Q(4), Q(0), Q(1, 20), 64)
        self.assertEqual((result["lower"], result["upper"], result["splits"]), (0, 0, 0))
