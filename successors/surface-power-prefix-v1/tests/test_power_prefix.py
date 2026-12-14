import copy
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit
import model
import numeric
import records
import study


def payload(ns):
    return {'schema': 'surface-power-prefix/1', 'units': {'surface_coordinate': 'mm', 'cycles': 'cycle'},
            'events': [{'surface_c_mm_exact': c, 'cycles_exact': str(n)} for c, n in zip(['1/10', '1/5', '1/2'], ns)]}


class PowerPrefixControls(unittest.TestCase):
    def test_linear_exponent_exact(self):
        self.assertEqual(model.fit(payload([0, 10, 40]))['s_interval'], [F(1), F(1)])

    def test_quadratic_growth_exact(self):
        self.assertEqual(model.fit(payload([0, 5, 8]))['surface_power_exponent_interval'], [F(2), F(2)])

    def test_decreasing_rate_exact(self):
        self.assertEqual(model.fit(payload([1, 2, 9]))['surface_power_exponent_interval'], [F(-1), F(-1)])

    def test_negative_root_doubling_exact(self):
        self.assertEqual(model.fit(payload([0, 25, 32]))['s_interval'], [F(-2), F(-2)])

    def test_known_quadratic_future_time(self):
        p = model.predict(payload([0, 5, 8]), model.ARMS[2], '1')
        self.assertEqual(p['reach_cycles'], ['9', '9'])

    def test_linear_candidate_matches_matched_baseline(self):
        obj = payload([0, 10, 40])
        for target in model.TARGETS:
            self.assertEqual(model.predict(obj, model.ARMS[0], target), model.predict(obj, model.ARMS[2], target))

    def test_cycle_origin_invariance(self):
        a, b = payload([0, 5, 8]), payload([1000, 1005, 1008])
        self.assertEqual(model.fit(a), model.fit(b))
        self.assertEqual(model.predict(a, model.ARMS[2], '1')['elapsed_cycles'], model.predict(b, model.ARMS[2], '1')['elapsed_cycles'])

    def test_cycle_scale_invariance(self):
        self.assertEqual(model.fit(payload([0, 5, 8])), model.fit(payload([0, 50, 80])))

    def test_log_limit_separate_decimal_check(self):
        lo, hi = numeric.ratio(0, 2, 5, 1, 2)
        with localcontext() as ctx:
            ctx.prec = 160
            true = (D(5) / 2).ln() / D(2).ln()
            self.assertLessEqual(audit.decimal(lo), true)
            self.assertGreaterEqual(audit.decimal(hi), true)

    def test_H_strict_order(self):
        intervals = [numeric.ratio(F(k, 2), 2, 5, 1, 2) for k in range(-4, 5)]
        self.assertTrue(all(a[1] < b[0] for a, b in zip(intervals, intervals[1:])))

    def test_noninteger_root_signs(self):
        lo, hi = numeric.root(F(2))
        self.assertLess(numeric.ratio(lo, 2, 5, 1, 2)[1], 2)
        self.assertGreater(numeric.ratio(hi, 2, 5, 1, 2)[0], 2)

    def test_independent_root_check(self):
        obj = payload([0, 10, 30])
        fitted = records.pack(model.fit(obj))
        with localcontext() as ctx:
            ctx.prec = 160
            point, exact = audit.check_fit(fitted, [0, 10, 30])
            self.assertFalse(exact)
            self.assertLess(audit.decimal(fitted['s_interval'][0]), point)
            self.assertGreater(audit.decimal(fitted['s_interval'][1]), point)

    def test_future_field_rejected(self):
        obj = payload([0, 5, 8])
        obj['failure_life'] = '9'
        with self.assertRaises(ValueError):
            model.check_prefix(obj)

    def test_wrong_coordinate_rejected(self):
        obj = payload([0, 5, 8])
        obj['events'][2]['surface_c_mm_exact'] = '1'
        with self.assertRaises(ValueError):
            model.check_prefix(obj)

    def test_nonmonotone_cycles_rejected(self):
        with self.assertRaises(ValueError):
            model.check_prefix(payload([0, 5, 5]))

    def test_wrong_units_rejected(self):
        obj = payload([0, 5, 8])
        obj['units']['surface_coordinate'] = 'm'
        with self.assertRaises(ValueError):
            model.check_prefix(obj)

    def test_missing_third_event_abstains(self):
        row = {'source_fields': {k: {'status': 'REPORTED_VALUE', 'value_exact': str(n)} for k, n in zip(['N_at_0.1mm', 'N_at_0.2mm', 'N_at_0.5mm'], [0, 5, 8])}}
        row['source_fields']['N_at_0.5mm'] = {'status': 'FAILED_BEFORE_REACH', 'value_exact': None}
        self.assertIsNone(model.prefix(row))

    def test_future_isolation_keeps_third_prefix_event(self):
        fields = {k: {'status': 'REPORTED_VALUE', 'value_exact': str(n)} for k, n in zip(['N_at_0.1mm', 'N_at_0.2mm', 'N_at_0.5mm'], [0, 5, 8])}
        fields.update({k: {'status': 'REPORTED_VALUE', 'value_exact': '20'} for k in ['N_at_1.0mm', 'N_at_2.5mm', 'Nf_cycles', 'B_per_cycle', 'linear_extent_mm', 'penetration_c_mm']})
        row = {'record_id': 'authored', 'source_fields': fields}
        result = study.isolation([row], records.load(records.HERE / 'inputs.json')['future_mutations'])
        self.assertEqual(result['prediction_slots_compared'], 48)

    def test_fracture_is_unscored(self):
        pred = model.predict(payload([0, 5, 8]), model.ARMS[2], '1')
        result = model.evaluate(pred, {'status': 'FAILED_BEFORE_REACH'}, {'status': 'REPORTED_VALUE', 'value_exact': '10'})
        self.assertEqual(result['status'], 'FRACTURE_BEFORE_REACH_UNSCORED')
        self.assertEqual(result['fracture_order'], 'BEFORE_REPORTED_FRACTURE_CONFLICT')
        self.assertIsNone(result['elapsed_relative_absolute_error'])

    def test_exact_ten_percent_boundary(self):
        prediction = {'cutoff_cycles_exact': '10', 'reach_cycles': ['21', '21']}
        result = model.evaluate(prediction, {'status': 'REPORTED_VALUE', 'value_exact': '20'}, {})
        self.assertEqual(result['elapsed_diagnostic'], 'WITHIN_10_PERCENT')


if __name__ == '__main__':
    unittest.main()
