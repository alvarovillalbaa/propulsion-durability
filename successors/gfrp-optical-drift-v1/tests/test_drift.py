from fractions import Fraction as Q
import unittest

from run_drift import coefficient, endpoints


class DriftTests(unittest.TestCase):
    def test_quadratic_contrast_gives_elapsed_time_coefficient(self):
        xs = tuple(map(Q, (53, 55, 57, 59)))
        self.assertEqual(coefficient(xs, 500, 1000), 1)

    def test_zero_allowed_is_a_closed_boundary(self):
        def passes(value):
            return {"status": "passes_necessary_checks", "value": value}

        result = endpoints(Q(0), Q(1), 12, passes)
        self.assertEqual(result["lower"], result["upper"])
        self.assertEqual(result["probes"], [])
