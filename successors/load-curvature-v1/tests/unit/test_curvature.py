from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import audit
import benchmark
import benchmark_audit
import record
import study


class LoadCurvatureTests(unittest.TestCase):
    def setUp(self):
        self.p = record.load(record.HERE/'protocol.json')
        self.layout = {'groups':[{'scope':'a','gamma':g,'variable':n}
                                 for g,n in [('1/5','u'),('1/2','v'),('3/5','w')]]}

    def test_uneven_grid_chord_signs_and_audit(self):
        convex,concave = list(study.curvature_rows(self.layout,'affine'))
        self.assertEqual(convex['coefficients'],{'u':-Q(1,4),'v':1,'w':-Q(3,4)})
        self.assertEqual(convex,audit.curvature_row(convex,self.layout,'convex'))
        self.assertEqual(concave,audit.curvature_row(concave,self.layout,'concave'))
        self.assertEqual(len(list(study.curvature_rows(self.layout,'convex'))),1)

    def test_strict_concavity_excludes_affine_and_convex(self):
        x = {'u':Q(0),'v':Q(3),'w':Q(3)}
        audit.check_curvature(x,self.layout,'concave')
        for shape in ('convex','affine'):
            with self.assertRaisesRegex(ValueError,'slope restriction'):
                audit.check_curvature(x,self.layout,shape)

    def test_curvature_does_not_join_specimens(self):
        outer = self.layout['groups'][0]
        groups = self.layout['groups'] + [{**outer,'scope':'b','variable':'z'}]
        self.assertEqual(len(list(study.curvature_rows({'groups':groups},'affine'))),2)

    def test_power_bracket_checks_exact_rational_root(self):
        gamma = Q(1,2)
        lo,hi = benchmark.rate_enclosure(gamma,self.p['paris'])
        self.assertLess(hi-lo,Q(1,10**16))
        self.assertLessEqual((lo/Q('72.7'))**100,Q(2,5)**513)
        self.assertLess(Q(2,5)**513,(hi/Q('72.7'))**100)

    def test_fixed_rates_binding_pair_and_reachable_chain(self):
        blocks = [{'block_id':'i','gamma':Q(1,4),'points':[(0,0,0),(1,1000,10000)]},
                  {'block_id':'j','gamma':Q(1,2),'points':[(2,2000,70000),(3,3000,90000)]}]
        rates = {Q(1,4):Q(1),Q(1,2):Q(2)}
        for t,expected in [(Q(0),Q(2)),(Q(1,2),Q(9,4))]:
            value,pair = benchmark.midpoint_optimum(blocks,rates,t)
            self.assertEqual(value,expected)
            role = {'midpoint_optimum_mm':value,'binding_source_pair':pair,'rate_enclosure_propagation_mm':0,
                    'literal_parameter_optimum_enclosure_mm':[value,value]}
            benchmark_audit.verify_role(role,t,blocks,rates,Q(0))
            with self.assertRaisesRegex(ValueError,'least allowance'):
                benchmark_audit.verify_role({**role,'midpoint_optimum_mm':value+1},t,blocks,rates,Q(0))

    def test_sources_keep_margins_and_censoring(self):
        specs,prior,files,ledger,blocks = record.source(self.p,lexical=True)
        self.assertEqual((len(specs),len(prior),len(ledger),len(blocks)),(4,20,52,46))
        self.assertEqual(sum(row['numeric_cells'] for row in files),100662)
        self.assertEqual(sum(row['status']=='NOT_OBSERVED' for row in ledger),6)


if __name__ == '__main__':
    unittest.main()
