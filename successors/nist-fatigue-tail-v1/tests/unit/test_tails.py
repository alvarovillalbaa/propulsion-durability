"""T2 likelihood, unit, binomial and source-purpose controls."""

import sys
import unittest
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import tails as t
import reference as r
DATA_TIER='T2'
VALUES=[1,2,3,5,8,13]


class T2TailControls(unittest.TestCase):
    def test_tier(self):self.assertEqual(DATA_TIER,'T2')
    def test_parsed_ties_remain_records(self):
        rows=t.parse_table('1 2\n2 3\n');self.assertEqual(len(rows),4);self.assertEqual(len({x['source_entry_id'] for x in rows}),4)
        self.assertTrue(all(x['physical_unit_id'] is None for x in rows))
    def test_malformed_table_refused(self):
        for value in ('1 0','1 -2','1 >20','1 nan','1'):
            with self.assertRaises(ValueError):t.parse_table(value)
    def test_forecast_and_transfer_use_blocked(self):
        for purpose in ('causal_rul','qualified_fatigue_curve','blade_life'):
            with self.assertRaises(ValueError):t.requested_use(purpose)
    def test_only_descriptive_purpose_admitted(self):self.assertTrue(t.requested_use('descriptive_marginal_reanalysis')['admitted'])
    def test_degenerate_or_nonfinite_data(self):
        for values in ([1,1],[0,1],[-1,2],[1,float('nan')]):
            with self.assertRaises(ValueError):t.fit(values)
    def test_pi_analytic_control(self):self.assertLess((t.pi()-D('3.14159265358979323846264338327950288419716939937510')).copy_abs(),D('1e-48'))
    def test_lognormal_geometric_control(self):
        out=t.fit([1,2,4])['lognormal']
        self.assertLess((D(out['mu_ln_cycles'])-t.CTX.ln(D(2))).copy_abs(),D('1e-50'))
    def test_score_root(self):
        out=t.fit(VALUES)['weibull'];self.assertLess(D(out['shape_score_residual']).copy_abs(),D('1e-35'))
    def test_independent_fits(self):
        a=t.fit(VALUES);b=r.fit(VALUES)
        for family in b:
            for key,value in b[family].items():self.assertLess(abs(float(a[family][key])-value)/max(1,abs(value)),1e-10)
    def test_time_unit_covariance(self):
        a=t.fit(VALUES);b=t.fit([1000*x for x in VALUES])
        self.assertLess((D(a['weibull']['shape'])-D(b['weibull']['shape'])).copy_abs(),D('1e-40'))
        self.assertLess((D(b['weibull']['scale_cycles'])-1000*D(a['weibull']['scale_cycles'])).copy_abs(),D('1e-20'))
        self.assertLess((D(b['lognormal']['sigma_ln_cycles'])-D(a['lognormal']['sigma_ln_cycles'])).copy_abs(),D('1e-40'))
    def test_ambient_context_cannot_change_fit(self):
        expected=t.fit(VALUES)
        with localcontext() as ctx:
            ctx.prec=6;self.assertEqual(t.fit(VALUES),expected)
    def test_exact_binomial(self):
        self.assertEqual(t.binomial_tail(4,1,F(1,10)),F(3439,10000));self.assertEqual(t.binomial_tail(4,2,F(1,2)),F(11,16))
    def test_independent_binomial_dp(self):
        p=F(1,7);probs=r.binomial_probabilities(8,p)
        for k in range(1,9):self.assertEqual(t.binomial_tail(8,k,p),sum(probs[k:]))
    def test_sample_size_minimality(self):self.assertEqual(t.minimum_n(F(1,10),F(95,100)),29)
    def test_small_n_cannot_support_extreme_tail(self):
        rows=t.order_statistic_rows([1,2,3,4],[F(1,1000)],[F(95,100)])
        self.assertIsNone(rows[0]['largest_supported_rank_under_iid_continuous']);self.assertFalse(rows[0]['empirical_confidence_claim_admitted'])
    def test_tail_quantile_order(self):
        out=t.quantiles(t.fit(VALUES),[F(1,1000),F(1,100),F(1,10)])
        for family in ('lognormal_cycles','weibull_cycles'):self.assertEqual(sorted(D(x[family]) for x in out),[D(x[family]) for x in out])
    def test_independent_quantiles(self):
        a=t.fit(VALUES);b=r.fit(VALUES)
        for row in t.quantiles(a,[F(1,1000),F(1,10)]):
            x,y=r.quantiles(b,F(row['failure_probability_exact']))
            self.assertAlmostEqual(float(row['lognormal_cycles']),x,places=10);self.assertAlmostEqual(float(row['weibull_cycles']),y,places=10)


if __name__=='__main__':unittest.main()
