from fractions import Fraction as Q
from pathlib import Path
import sys
from unittest import TestCase

from audit_order import certificate
from ordered_area import aggregate, fixed

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "crack-front-area-v1"))
try:
    from area import area_interval
finally:
    sys.path.pop(0)


class OrderedAreaTests(TestCase):
    def test_pointwise_order_can_force_growth_when_total_constraint_gives_zero(self):
        xx = (Q(1, 2), Q(3, 2))
        a, b = (Q(0), Q(0)), (Q(1), Q(0))
        fit = (Q(1), Q(1), Q(0))
        card = fixed(xx, a, xx, b, Q(3), fit, Q(0), area_interval)
        self.assertEqual(card["uncoupled"][0], Q(-7, 4))
        self.assertEqual(card["ordered"][0], Q(1, 2))
        self.assertEqual(card, certificate(xx, a, xx, b, Q(3), fit, Q(0)))

    def test_diameter_does_not_allow_retreat_at_a_coincident_probe(self):
        xx, yy = (Q(1),), (Q(2),)
        a, b = (Q(2),), (Q(0),)
        fit = (Q(0), Q(0), Q(10))
        rejected = fixed(xx, a, xx, b, Q(3), fit, Q(1, 4), area_interval)
        self.assertEqual(rejected["status"], "pointwise_conflict")
        self.assertIsNone(rejected["ordered"])
        accepted = fixed(xx, a, yy, b, Q(3), fit, Q(1, 4), area_interval)
        self.assertEqual(accepted["status"], "bounded")
        self.assertEqual(accepted["ordered"][0], Q(0))

    def test_continuous_regularization_approaches_the_exact_interval(self):
        xx = (Q(1), Q(2))
        a, b = (Q(0), Q(0)), (Q(2), Q(1))
        fit = (Q(2), Q(1), Q(1, 2))
        limit = certificate(xx, a, xx, b, Q(3), fit, Q(0))["ordered"]
        rough = certificate(xx, a, xx, b, Q(3), fit, Q(0), Q(1, 10))["ordered"]
        fine = certificate(xx, a, xx, b, Q(3), fit, Q(0), Q(1, 100))["ordered"]
        self.assertLessEqual(limit[0], fine[0])
        self.assertLessEqual(fine[0], rough[0])
        self.assertLessEqual(rough[1], fine[1])
        self.assertLessEqual(fine[1], limit[1])

    def test_shared_endpoints_enclose_interior_translations_with_asymmetric_slopes(self):
        a, b = (Q(0), Q(1)), (Q(2), Q(2))
        fit = (Q(3, 2), Q(1, 2), Q(1, 4))

        def at(x):
            coords = (Q(1) + x, Q(2) + x)
            return fixed(coords, a, coords, b, Q(3), fit, Q(1, 10), area_interval)

        lower, upper = aggregate([at(Q(-1, 2)), at(Q(1, 2))])["ordered"]
        for step in range(-7, 8):
            v, w = at(Q(step, 16))["ordered"]
            self.assertLessEqual(lower, v)
            self.assertLessEqual(w, upper)
