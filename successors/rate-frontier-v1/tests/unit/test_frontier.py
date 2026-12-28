"""Small analytic and exhaustive bounded-growth controls before full outcomes."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import kernel as k
import audit as a
N=list(map(F,[0,1,2,10]));A=[0,40000,10000,60000]


class FrontierControls(unittest.TestCase):
    def test_two_point_rate_bound(self):self.assertEqual(k.oracle([0,10],[0,10000],F(1,20))['minimum_allowance_mm'],F(1,4))
    def test_two_point_attainment(self):self.assertEqual(k.path([0,10],[0,10000],F(1,20),F(1,4)),[F(1,4),F(3,4)])
    def test_zero_cap_range(self):self.assertEqual(k.oracle([0,1,2],[-10000,30000,0],0)['minimum_allowance_mm'],2)
    def test_decreasing_has_fixed_floor(self):
        for v in [0,F(1,10),100]:self.assertEqual(k.oracle([0,1,2],[30000,20000,10000],v)['minimum_allowance_mm'],1)
    def test_singleton(self):self.assertEqual(k.frontier([0],[-10000])['monotone_floor_mm'],0)
    def test_degenerate_rate_domain(self):
        curve=k.frontier([0,1],[20000,10000]);self.assertEqual(curve['Vmax_mm_per_cycle'],0);self.assertEqual(curve['segments'],[]);self.assertTrue(curve['exact_frontier_closed'])
    def test_zigzag_breakpoints(self):
        curve=k.frontier(N,A);self.assertTrue(curve['exact_frontier_closed']);self.assertEqual([s['start_rate'] for s in curve['segments']],[F(0),F(2,9),F(1)])
    def test_sufficient_tail(self):
        curve=k.frontier(N,A);self.assertEqual(curve['Vmax_mm_per_cycle'],4)
        for v in [4,40,400]:self.assertEqual(k.oracle(N,A,v)['minimum_allowance_mm'],F(3,2))
    def test_complete_curve_control(self):
        curve=k.frontier(N,A)
        for j in range(401):
            v=F(j,100);s=next((s for s in curve['segments'] if s['start_rate']<=v<=s['end_rate']),None)
            predicted=k.value(s['active_constraint'],v) if s else curve['tail_allowance_mm'];self.assertEqual(predicted,k.oracle(N,A,v)['minimum_allowance_mm'])
    def test_suffix_oracle_parity(self):
        for v in [0,F(2,9),F(3,10),1,4]:
            r=k.oracle(N,A,v);value,active=a.oracle(N,[F(x,10000) for x in A],F(v));self.assertEqual(value,r['minimum_allowance_mm']);self.assertEqual(active, {key:str(val) if isinstance(val,F) else val for key,val in r['active_constraint'].items()})
    def test_enumerated_optimum(self):
        grid=[F(i,2) for i in range(-2,3)]
        for values in product([-1,0,1],repeat=3):
            for v in [0,1,2]:
                possible=[z for z in product(grid,repeat=3) if all(0<=b-a<=v for a,b in zip(z,z[1:]))]
                best=min(max(abs(x-y) for x,y in zip(z,values)) for z in possible)
                self.assertEqual(k.oracle([0,1,2],[10000*y for y in values],v)['minimum_allowance_mm'],best)
    def test_independent_path_recovery(self):
        for v in [0,F(1,10),F(1,2),4]:
            e=k.oracle(N,A,v)['minimum_allowance_mm'];self.assertEqual(k.path(N,A,v,e),a.recovered_path(N,[F(x,10000) for x in A],v,e))
    def test_inverse_rise_certificate(self):
        r=k.inverse(k.frontier([0,10],[0,10000]),F(1,10));self.assertEqual(r['minimum_rate_mm_per_cycle'],F(2,25));self.assertEqual(r['lower_witness_constraint']['kind'],'RISE_CAP')
    def test_inverse_zero_rate(self):self.assertEqual(k.inverse(k.frontier(N,A),3)['minimum_rate_mm_per_cycle'],0)
    def test_inverse_infeasible(self):self.assertEqual(k.inverse(k.frontier(N,A),1)['status'],'INFEASIBLE_ANY_RATE')
    def test_inverse_floor_boundary(self):self.assertEqual(k.inverse(k.frontier(N,A),F(3,2))['minimum_rate_mm_per_cycle'],1)
    def test_truncated_frontier_remains_open(self):
        c=k.frontier(N,A,2);self.assertFalse(c['exact_frontier_closed']);self.assertEqual(c['oracle_calls'],2);self.assertGreater(c['segments'][0]['maximum_gap_mm'],0)
    def test_truncated_inverse_not_promoted(self):self.assertEqual(k.inverse(k.frontier(N,A,2),2)['status'],'UNRESOLVED_RATE_FRONTIER')
    def test_clock_translation(self):self.assertEqual(k.frontier(N,A),k.frontier([x+1000 for x in N],A))
    def test_signed_origin_translation(self):
        for v in [0,F(1,10),1]:
            x=k.oracle(N,A,v);y=k.oracle(N,[a-100000 for a in A],v);self.assertEqual(x,y)
            self.assertEqual(k.path(N,[a-100000 for a in A],v,x['minimum_allowance_mm']),[a-10 for a in k.path(N,A,v,x['minimum_allowance_mm'])])
    def test_coordinate_unit_scaling(self):self.assertEqual(k.oracle(N,[2*x for x in A],F(1,5))['minimum_allowance_mm'],2*k.oracle(N,A,F(1,10))['minimum_allowance_mm'])
    def test_invalid_empty_source(self):
        with self.assertRaises(ValueError):k.frontier([],[])
    def test_invalid_clock_and_rate(self):
        with self.assertRaises(ValueError):k.oracle([0,0],[0,1],0)
        with self.assertRaises(ValueError):k.oracle([0,1],[0,1],-1)
    def test_impossible_boxes_refused(self):
        with self.assertRaises(ValueError):k.path([0,1],[0,10000],F(0),F(0))


if __name__=='__main__':unittest.main()
