from fractions import Fraction as Q
from itertools import product
import unittest

from cover import Form, Model, envelope, inverse_norm, outward, split, target_bound
from run import JOINT, module


class CoverTests(unittest.TestCase):
    def test_outward_rounding_and_overlapping_split(self):
        rounded = outward([(Q(-1, 3), Q(1, 3)), (Q(1, 7), Q(6, 7))], 10)
        self.assertEqual(rounded, ((-4, 4), (1, 9)))
        left, right = split(rounded, 1)
        self.assertEqual(left, ((-4, 4), (1, 5)))
        self.assertEqual(right, ((-4, 4), (5, 9)))
        lo, hi = Form.compile([Q(1), Q(-1, 2)], 10).range(rounded)
        self.assertEqual((lo, hi), (Q(-17, 20), Q(7, 20)))

    def test_normalized_score_outward_bracket(self):
        v = Q(27, 13)
        lo, hi = inverse_norm(v, 10**12)
        self.assertLessEqual(lo**2 * v, 1)
        self.assertGreaterEqual(hi**2 * v, 1)
        self.assertEqual(hi - lo, Q(1, 10**12))

    def test_envelope_dominates_both_plateaus_and_interior(self):
        model = Model(1, None, None, (), Q(1), (Form((1,), 1),), (Form((3,), 1),), ())
        (e,), (b,), (offset,) = envelope(model, ((0, 1),))
        for p, seen in product((Q(0), Q(1, 3), Q(1)), map(Q, (-1, 0, 1, 2))):
            # Exposure is 2p and blocks is p.
            self.assertLessEqual(abs(2 * p - seen) - abs(p - seen),
                                 offset + abs(e - seen) - abs(b - seen))

    def test_coherent_target_prevents_two_independent_minimum_increments(self):
        joint = module("test_target_joint", JOINT / "joint.py")
        target = [(Q(0), Q(0)), (Q(1), Q(2)), (Q(3), Q(3))]
        prediction = ([Q(2)] * 2, [Q(1)] * 2, [Q(0)] * 2)
        for audit in (False, True):
            self.assertEqual(target_bound(target, prediction, Q(-1, 1000), joint, audit),
                             (Q(0), "joint"))


if __name__ == "__main__":
    unittest.main()
