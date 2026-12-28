from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys
from unittest import TestCase

from audit_drift import excluded_intervals, interpolate
from relative import arrangement, coefficients, quadratic, relative_domain, shifts
from sharp_drift import lower_at, optimize, strip_vertices

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "crack-front-area-v1"))
try:
    from area import area_interval
finally:
    sys.path.pop(0)


class RelativeShiftTests(TestCase):
    def setUp(self):
        self.sites = tuple(map(Q, (2, 5, 8)))
        self.before = tuple(map(Q, (0, 2, 0)))
        self.after = tuple(map(Q, (6, 8, 6)))
        self.fit = tuple(map(Q, (1, 3, 1)))
        self.noise = Q(1, 4)
        self.width, self.radius = Q(10), Q(1)

    def test_box_corners_can_miss_the_true_projected_lower_bound(self):
        x, a, b, w, fit, noise, r = self.sites, self.before, self.after, self.width, self.fit, self.noise, self.radius
        card = optimize(x, a, b, w, fit, noise, r, {"independent": 2 * r}, area_interval)["independent"]
        inner = card["lower_shift_mm"]
        self.assertEqual(card["ordered"], (Q(10), Q(249, 2)))
        self.assertEqual(inner, (Q(1, 2), Q(-1)))
        self.assertLess(card["ordered"][0], min(lower_at(x, a, b, w, fit, noise, p, q)
                                                 for p, q in strip_vertices(r, 2 * r)))

    def test_exact_coincidence_can_be_excluded_from_a_feasible_span(self):
        sites = (Q(5),)
        older, newer = (Q(2),), (Q(1),)
        fit = (Q(1), Q(1), Q(1))
        domain = (sites, older, newer, fit, Q(0), Q(1), (Q(0), Q(2)))
        self.assertEqual(relative_domain(*domain), ({Q(-2), Q(2)}, [(Q(-2), Q(0)), (Q(0), Q(2))]))
        self.assertEqual(relative_domain(*domain), excluded_intervals(*domain))
        arms = optimize(sites, older, newer, Q(10), fit, Q(0), Q(1),
                        {"independent": Q(2), "shared": Q(0)}, area_interval)
        self.assertEqual(arms["shared"]["status"], "pointwise_conflict")
        self.assertEqual(arms["independent"]["status"], "bounded")

    def test_piece_integrals_match_independent_quadrature(self):
        for side, endpoint in product((-1, 1), (0, 1)):
            a, b = sorted((Q(0), side * 2 * self.radius))
            for cell in arrangement(self.sites, self.before, self.after, self.width, self.fit,
                                    self.noise, shifts(self.radius, side, endpoint), a, b):
                self.assertEqual(coefficients(cell), interpolate(cell))

    def test_ordered_hulls_enclose_interior_shifts_and_nest(self):
        x, a, b, w, fit, noise, r = self.sites, self.before, self.after, self.width, self.fit, self.noise, self.radius
        arms = optimize(x, a, b, w, fit, noise, r, {"independent": 2 * r, "drift": r / 2, "shared": Q(0)}, area_interval)
        for label, cap in (("independent", 2 * r), ("drift", r / 2), ("shared", Q(0))):
            low = arms[label]["ordered"][0]
            self.assertTrue(arms["independent"]["ordered"][0] <= low <= arms["shared"]["ordered"][0])
            for i, j in product(range(-4, 5), repeat=2):
                u, v = Q(i, 4), Q(j, 4)
                if abs(v - u) <= cap:
                    self.assertLessEqual(low, lower_at(x, a, b, w, fit, noise, u, v))

    def test_hinge_cell_can_have_an_interior_stationary_minimum(self):
        # Two antiderivative boundaries moving through a downward and an upward slope.
        cell = (Q(-1), Q(1), (Q(1), Q(0)), (Q(1), Q(2)),
                [(Q(-1), (Q(0), Q(1))), (Q(1), (Q(0), Q(-1)))],
                {(Q(1), Q(0)), (Q(1), Q(2)), (Q(0), Q(1))})
        poly = coefficients(cell)
        self.assertEqual(poly, (Q(1), Q(0), Q(1)))
        self.assertEqual(poly, interpolate(cell))
        self.assertLess(quadratic(poly, Q(0)), quadratic(poly, Q(1, 2)))
