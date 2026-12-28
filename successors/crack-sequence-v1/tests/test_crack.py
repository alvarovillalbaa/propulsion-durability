"""Exposed T2 arithmetic, activation and first-passage controls."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import records
import bounds
import kernel


class CrackControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = records.load(records.HERE/'protocol.json'); cls.blocks = {'L': Q(1, 4), 'H': Q(3, 4)}; cls.durations = {'L': Q(2), 'H': Q(1)}

    def test_exact_dyadic(self):
        x = bounds.I(Q(1, 8)); self.assertEqual(x.lo, x.hi); self.assertEqual(x.lo, Q(1, 8))

    def test_nondyadic_outward(self):
        x = bounds.I(Q(1, 3)); self.assertTrue(x.lo < Q(1, 3) < x.hi); self.assertEqual(x.b-x.a, 1)

    def test_interval_product(self):
        x = bounds.I(Q(1, 3))*bounds.I(Q(2, 7)); self.assertTrue(x.lo <= Q(2, 21) <= x.hi)

    def test_interval_division(self):
        x = bounds.I(Q(1, 3))/bounds.I(Q(2, 7)); self.assertTrue(x.lo <= Q(7, 6) <= x.hi)

    def test_zero_denominator(self):
        with self.assertRaises(ValueError):
            bounds.I(1)/bounds.I(-1, 1)

    def test_exp_zero(self):
        self.assertEqual(bounds.exp(bounds.I(0)).dump(), [bounds.SCALE, bounds.SCALE])

    def test_exp_independent(self):
        with localcontext() as ctx:
            ctx.prec = 110; value = Q(D(1).exp()); x = bounds.exp(bounds.I(1))
        self.assertTrue(x.lo <= value <= x.hi)

    def test_exp_domain(self):
        for x in (Q(-1), Q(2)):
            with self.assertRaises(ValueError):
                bounds.exp(bounds.I(x))

    def test_log_one(self):
        self.assertEqual(bounds.log(bounds.I(1)).dump(), [0, 0])

    def test_log_independent_positive_and_negative(self):
        with localcontext() as ctx:
            ctx.prec = 110
            for value in (Q(1, 4), Q(3, 2), Q(4)):
                exact = Q((D(value.numerator)/D(value.denominator)).ln()); result = bounds.log(bounds.I(value))
                self.assertTrue(result.lo <= exact <= result.hi)

    def test_log_domain(self):
        with self.assertRaises(ValueError):
            bounds.log(bounds.I(Q(1, 8)))

    def test_inactive_threshold(self):
        x, on = kernel.flow(bounds.I(Q(3, 5)), Q(1, 16), Q(1), Q(1, 16))
        self.assertFalse(on); self.assertTrue(x.lo <= Q(3, 5) <= x.hi)

    def test_threshold_equality_active(self):
        self.assertTrue(kernel.active(bounds.I(1), Q(1, 16), Q(1, 16)))

    def test_unresolved_threshold_not_midpoint(self):
        with self.assertRaises(ValueError):
            kernel.active(bounds.I(Q(9, 10), Q(11, 10)), Q(1), Q(1))

    def test_active_growth(self):
        x, on = kernel.flow(bounds.I(1), Q(1, 4), Q(1), Q(0)); self.assertTrue(on); self.assertGreater(x.lo, 1)

    def test_zero_duration(self):
        x, _ = kernel.flow(bounds.I(1), Q(1, 4), Q(0), Q(0)); self.assertEqual(x.dump(), bounds.I(1).dump())

    def test_immediate_fracture(self):
        r = kernel.path(Q(2), Q(0), Q(0), 'HL', self.blocks, self.durations, self.p)
        self.assertEqual(r['outcome'], 'FRACTURE_AT_ENTRY'); self.assertEqual(r['first_event']['local_tau_dyadic'], [0, 0])

    def test_during_block_fracture(self):
        r = kernel.path(Q(1), Q(0), Q(0), 'LH', self.blocks, self.durations, self.p)
        self.assertEqual(r['outcome'], 'FRACTURE_DURING_BLOCK'); self.assertEqual(r['first_event']['block'], 'H')

    def test_event_free_end_not_failure(self):
        r = kernel.path(Q(1), Q(0), Q(0), 'HL', self.blocks, self.durations, self.p)
        self.assertEqual(r['outcome'], 'NO_EVENT_BY_END'); self.assertIsNone(r['first_event'])

    def test_unexecuted_after_fracture(self):
        r = kernel.path(Q(2), Q(0), Q(0), 'HL', self.blocks, self.durations, self.p)
        self.assertEqual(r['attained_blocks'][1]['status'], 'UNEXECUTED'); self.assertIsNone(r['attained_blocks'][1]['end_x_dyadic'])

    def test_same_ungated_endpoint_different_event(self):
        a = kernel.path(Q(1), Q(0), Q(0), 'LH', self.blocks, self.durations, self.p)
        b = kernel.path(Q(1), Q(0), Q(0), 'HL', self.blocks, self.durations, self.p)
        self.assertEqual(a['untruncated_active_dose_exact'], b['untruncated_active_dose_exact']); self.assertNotEqual(a['outcome'], b['outcome'])

    def test_threshold_swap_can_change_endpoint(self):
        durations = {'L': Q(1), 'H': Q(1)}
        low = kernel.path(Q(3, 5), Q(1, 4), Q(0), 'LH', self.blocks, durations, self.p)
        high = kernel.path(Q(3, 5), Q(1, 4), Q(0), 'HL', self.blocks, durations, self.p)
        self.assertLess(Q(low['untruncated_active_dose_exact']), Q(high['untruncated_active_dose_exact']))

    def test_same_active_maps_commute(self):
        a = kernel.path(Q(3, 2), Q(1, 8), Q(1, 2), 'LH', self.blocks, self.durations, self.p)
        b = kernel.path(Q(3, 2), Q(1, 8), Q(1, 2), 'HL', self.blocks, self.durations, self.p)
        self.assertEqual(a['untruncated_active_dose_exact'], b['untruncated_active_dose_exact'])

    def test_counterfactual_flag(self):
        r = kernel.path(Q(2), Q(0), Q(0), 'HL', self.blocks, self.durations, self.p)
        self.assertFalse(r['untruncated_continuation_is_attained_after_fracture'])

    def test_width_gate_not_relaxed(self):
        p = dict(self.p, state_width_max_exact='1e-40')
        with self.assertRaises(ValueError):
            kernel.path(Q(3, 5), Q(0), Q(0), 'LH', self.blocks, self.durations, p)

    def test_domain_and_complete_order(self):
        for x, eta, R, order in ((Q(0), Q(0), Q(0), 'LH'), (Q(1), Q(-1), Q(0), 'LH'), (Q(1), Q(0), Q(1), 'LH'), (Q(1), Q(0), Q(0), 'LL')):
            with self.assertRaises(ValueError):
                kernel.path(x, eta, R, order, self.blocks, self.durations, self.p)

    def test_strict_exclusive_records(self):
        with tempfile.TemporaryDirectory(prefix='ae05-crack-') as temporary:
            p = Path(temporary)/'one.json'; records.write(p, {'value': '1/3'}); self.assertEqual(records.load(p), {'value': '1/3'})
            with self.assertRaises(FileExistsError):
                records.write(p, {})
            for text in ('{"x":1,"x":2}', '{"x":NaN}'):
                p = Path(temporary)/'bad.json'; p.write_text(text)
                with self.assertRaises(ValueError):
                    records.load(p)


if __name__ == '__main__':
    unittest.main()
