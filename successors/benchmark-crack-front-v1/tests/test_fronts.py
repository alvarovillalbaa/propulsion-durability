from fractions import Fraction as Q
import unittest

from checks import check_comparison, check_geometry
from fronts import Curve, absolute_area, compare, crop, geometry
from run import preference


def curve(x, y):
    return Curve(tuple(map(Q, x)), tuple(map(Q, y)))


class FrontTests(unittest.TestCase):
    def test_scalar_minimax_and_three_query_geometry(self):
        front = curve([0, 1, 2], [2, 0, 6])
        probes = list(map(Q, ("1/4", "1/2", "3/4")))
        record = geometry(front, probes)
        self.assertEqual(record["width_mean_mm"], Q(2))
        self.assertEqual(record["probe_extensions_mm"], [Q(1), Q(0), Q(3)])
        self.assertEqual(record["best_scalar_mm"], Q(3))
        self.assertEqual(record["unavoidable_scalar_max_error_mm"], Q(3))
        check_geometry(front, front, probes, record)

    def test_known_translation_exactly_recovers_old_shape(self):
        first = curve([0, 1, 2], [0, 2, 0])
        last = curve([0, Q(1, 2), 1, 2], [5, 6, 7, 5])
        output = compare(first, last, Q(1), 10**9)
        self.assertEqual(output["flat"]["width_MAE_mm"], [Q(1), Q(1)])
        self.assertEqual(output["shifted"]["width_MAE_mm"], [Q(0), Q(0)])
        self.assertEqual(output["shifted"]["maximum_error_mm"], 0)
        check_comparison(first, last, Q(1), 10**9, output)

    def test_crop_requires_observed_support(self):
        sample = curve([0, 1, 2], [0, 4, 0])
        cropped = crop(sample, Q(1, 2), Q(3, 2))
        self.assertEqual(cropped.extension, (Q(2), Q(4), Q(2)))
        with self.assertRaises(ValueError):
            crop(sample, Q(0), Q(3))

    def test_zero_crossing_and_indeterminate_enclosure(self):
        self.assertEqual(absolute_area(Q(-1), Q(2), Q(1)), Q(5, 6))
        self.assertEqual(preference([Q(1, 3), Q(1, 2)], [Q(1, 2), Q(2, 3)]), "enclosures_overlap")


if __name__ == "__main__":
    unittest.main()
