from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_joint import independent_range
from joint import extrema, pivot_floors, stationary


class Quadratic:
    def __init__(self, pieces, knots=(-5, 5)):
        self.knots = tuple(map(Q, knots))
        self.pieces = [tuple(map(Q, row)) for row in pieces]
        self.stationary = stationary(self)

    def piece(self, x):
        i = min(sum(k <= x for k in self.knots) - 1, len(self.pieces) - 1)
        return self.pieces[i]

    def at(self, x):
        a, b, c = self.piece(x)
        return (a * x + b) * x + c

    value = at


class JointTests(unittest.TestCase):
    def test_interior_pair_minimum(self):
        fs = [Quadratic([(-1, -2, -1)]), Quadratic([(1, -2, 1)])]
        timing = Q(1, 4), Q(3, 4)
        lo, hi = extrema(fs, timing, Q(5), Q(5))
        self.assertEqual(lo, (0, -2, 4))
        self.assertEqual((lo[0], hi[0]), independent_range(fs, timing, Q(5), Q(5)))

    def test_joint_boundary_pieces_for_both_directions(self):
        fs = [Quadratic([(1, 0, 0), (0, 0, 0)], (-5, 0, 5)),
              Quadratic([(0, 0, 0), (1, 0, 0)], (-5, 0, 5))]
        for cap in (Q(2), Q(10)):
            for timing in ((Q(0), Q(1)), (Q(1), Q(0))):
                lo, hi = extrema(fs, timing, Q(5), cap)
                self.assertEqual((lo[0], hi[0]), (Q(-25), Q(25)))
                self.assertEqual((lo[0], hi[0]), independent_range(fs, timing, Q(5), cap))

    def test_shared_path_and_identical_fronts(self):
        fs = [Quadratic([(1, -4, 4)])] * 2
        timing = Q(1, 3), Q(2, 3)
        lo, hi = extrema(fs, timing, Q(5), Q(0))
        self.assertEqual((lo[0], hi[0]), (0, 0))
        self.assertEqual(independent_range(fs, timing, Q(5), Q(0)), (0, 0))
        fs = [Quadratic([(0, 0, 0)]), fs[0]]
        self.assertEqual(extrema(fs, timing, Q(5), Q(0))[0], (0, 2, 0))

    def test_reversal_sign_and_actual_step_in_floor(self):
        pairs = [((Q(2), 0, 0), (Q(3), 0, 0)), ((Q(-5), 0, 0), (Q(-4), 0, 0))]
        self.assertEqual(pivot_floors(pairs, [Q(1), Q(1, 2)], Q(2)), [4, 4, 1])
