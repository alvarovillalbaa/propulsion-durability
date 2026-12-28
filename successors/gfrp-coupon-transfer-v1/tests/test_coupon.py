from decimal import Decimal as D, localcontext
import unittest

from audit_coupon import check_group
from coupon import bin_number, compare, power_fit


METHODS = ["equal_specimen_paris", "rate_weighted_paris", "same_bin_donor_median"]
PLAN = {
    "energy_min_J_m2": 150, "energy_max_J_m2": 160, "energy_bin_width_J_m2": 5,
    "fit_reference_J_m2": 155, "minimum_rows_per_bin_per_specimen": 5,
    "comparison_factor": 2, "methods": METHODS
}


def bins(a, b):
    return {"bins": [{"count": 5, "median_rate_mm_per_cycle": D(x)} for x in (a, b)]}


class CouponTests(unittest.TestCase):
    def test_exact_bin_boundaries(self):
        self.assertIsNone(bin_number(D("149.999"), 150, 400, 5))
        self.assertEqual(bin_number(D("154.999"), 150, 400, 5), 0)
        self.assertEqual(bin_number(D(155), 150, 400, 5), 1)
        self.assertEqual(bin_number(D(400), 150, 400, 5), 49)
        self.assertIsNone(bin_number(D(401), 150, 400, 5))

    def test_weighted_fit_of_an_exact_line(self):
        self.assertEqual(power_fit([(D(0), D(-3), D(2)), (D(1), D(-1), D(4)), (D(2), D(1), D(4))]),
                         {"log10_rate_at_reference": -3, "exponent": 2})

    def test_held_out_rates_never_change_donor_predictions(self):
        with localcontext() as ctx:
            ctx.prec = 50
            a = {"one": bins("0.01", "0.02"), "two": bins("0.03", "0.04"), "test": bins("0.01", "0.02")}
            b = a | {"test": bins("0.2", "0")}
            left, right = compare(a, PLAN), compare(b, PLAN)
            self.assertEqual(left["cohort_bins"], right["cohort_bins"])
            for model in METHODS:
                get = lambda outcome: [p["prediction_log10"] for p in outcome["folds"]["test"]["methods"][model]["points"]]
                self.assertEqual(get(left), get(right))
            self.assertTrue(right["within_bin_spread"]["0"]["factor_two_impossible"])
            self.assertIsNone(right["within_bin_spread"]["1"])
            inputs = {n: [(b["count"], b["median_rate_mm_per_cycle"]) for b in source["bins"]] for n, source in a.items()}
            self.assertEqual(check_group(PLAN, inputs, left["cohort_bins"], left)["forecasts_checked"], 18)
