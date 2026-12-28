from fractions import Fraction as Q
from typing import NamedTuple
import unittest

from audit import exact_range, evaluator
from bands import Contrast, bounds, project


class Profile(NamedTuple):
    positions: tuple
    extension: tuple

    def at(self, x):
        for a, b, g, h in zip(self.positions, self.positions[1:], self.extension, self.extension[1:]):
            if a <= x <= b:
                return g + (h - g) * (x - a) / (b - a)
        raise ValueError("fixture coordinate outside support")


class BandTests(unittest.TestCase):
    def setUp(self):
        self.radius = Q(1)
        self.edges = tuple(map(Q, (1, 2, 4, 5)))

    def test_independent_axial_offset_and_tilt_cancel(self):
        y = tuple(map(Q, range(7)))
        conditions = [tuple(abs(x - 3) for x in y), tuple(abs(x - 3) + 8 - 2*x for x in y)]
        first, second = [project(Profile(y, h), self.edges, self.radius)[0] for h in conditions]
        self.assertEqual(first, second)
        self.assertEqual(first.at(Q(0)), 2)

    def test_shared_shift_preserves_identical_contrast(self):
        convex = Contrast((Q(-1), Q(1)), ((Q(1), Q(0), Q(0)),))
        shared = bounds(convex, convex, self.radius, Q(0))
        independent = bounds(convex, convex, self.radius, Q(2))
        self.assertEqual([x[0] for x in shared], [0, 0])
        self.assertEqual([x[0] for x in independent], [-1, 1])

    def test_coupled_stationary_witness(self):
        earlier = Contrast((Q(-1), Q(1)), ((Q(1), Q(0), Q(0)),))
        later = Contrast((Q(-1), Q(1)), ((Q(-1), Q(1), Q(0)),))
        _, upper = bounds(earlier, later, self.radius, Q(1, 4))
        self.assertEqual(upper, (Q(7, 32), Q(1, 8), Q(3, 8)))

    def test_translated_front_matches_independent_integration(self):
        y = tuple(map(Q, range(7)))
        one = tuple(map(Q, (0, 2, 1, 2, 7, 4, 5)))
        two = tuple(map(Q, (1, 4, 2, 5, 8, 7, 6)))
        g, _ = project(Profile(y, one), self.edges, self.radius)
        h, _ = project(Profile(y, two), self.edges, self.radius)
        left, right = [evaluator(y, a, self.edges, self.radius) for a in (one, two)]
        lower, upper = bounds(g, h, self.radius, Q(1, 2))
        self.assertEqual((lower[0], upper[0]), exact_range(left, right, self.radius, Q(1, 2)))


if __name__ == "__main__":
    unittest.main()
