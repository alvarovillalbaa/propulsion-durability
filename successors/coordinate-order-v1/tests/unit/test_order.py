from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import model
import audit
import record
def feasible(y,D):
    return [z for z in product(*(range(2*a-D,2*a+D+1) for a in y)) if all(a<=b for a,b in zip(z,z[1:]))]
class Order(unittest.TestCase):
    def test_two_point_midpoint(self): self.assertEqual(model.solve([4,2]),(2,(0,1),[6,6],[6,6]))
    def test_half_reported_quantum(self):
        D,p,L,U=model.solve([1,0]); self.assertEqual(Q(D,20000),Q(1,20000)); self.assertEqual(L,U); self.assertEqual(L,[1,1])
    def test_signed_origin_not_clipped(self): self.assertEqual(model.solve([-4,-6]),(2,(0,1),[-10,-10],[-10,-10]))
    def test_increasing_exact_path(self): self.assertEqual(model.solve([1,2,3]),(0,(0,0),[2,4,6],[2,4,6]))
    def test_constant_zero_allowance(self): self.assertEqual(model.solve([-2,-2,-2]),(0,(0,0),[-4,-4,-4],[-4,-4,-4]))
    def test_lexicographic_critical_pair(self): self.assertEqual(model.solve([4,3,4,3])[:2],(1,(0,1)))
    def test_nonadjacent_drawdown(self): self.assertEqual(model.solve([5,4,3,2])[:2],(3,(0,3)))
    def test_suffix_controller_parity_exhaustive(self):
        for y in product(range(4),repeat=4): self.assertEqual(model.solve(list(y)),audit.independent_bounds(list(y)))
    def test_optimality_by_small_grid_enumeration(self):
        for y in product(range(3),repeat=3):
            D,_,L,U=model.solve(list(y)); self.assertTrue(feasible(y,D))
            if D: self.assertFalse(feasible(y,D-1))
    def test_pointwise_extrema_by_enumeration(self):
        for y in product(range(3),repeat=3):
            D,_,L,U=model.solve(list(y)); paths=feasible(y,D)
            self.assertEqual(L,[min(z[i] for z in paths) for i in range(3)]); self.assertEqual(U,[max(z[i] for z in paths) for i in range(3)])
    def test_sharp_all_pairs_by_enumeration(self):
        for y in product(range(3),repeat=4):
            D,_,L,U=model.solve(list(y)); paths=feasible(y,D)
            for i in range(3):
                for j in range(i+1,4):
                    deltas=[z[j]-z[i] for z in paths]; self.assertEqual(model.increment(L,U,i,j),(min(deltas),max(deltas)))
    def test_complete_attaining_paths(self):
        for y in [[0,5,4,6,2],[5,4,1,0],[-5,-3,-4,2]]:
            D,_,L,U=model.solve(y)
            for i in range(len(y)-1):
                for j in range(i+1,len(y)):
                    low,high=model.attaining_paths(L,U,i,j); self.assertEqual((low[j]-low[i],high[j]-high[i]),model.increment(L,U,i,j))
                    for z in [low,high]: self.assertTrue(all(a<=v<=b for a,v,b in zip(L,z,U))); self.assertTrue(all(a<=b for a,b in zip(z,z[1:])))
    def test_forced_flat_pair(self):
        _,_,L,U=model.solve([0,3,1,4]); self.assertEqual(model.increment(L,U,1,2),(0,0))
    def test_origin_translation(self):
        y=[-1,3,1,5]; a=model.solve(y); b=model.solve([v+7 for v in y]); self.assertEqual(a[:2],b[:2]); self.assertEqual(b[2],[v+14 for v in a[2]]); self.assertEqual(b[3],[v+14 for v in a[3]])
    def test_coordinate_unit_scaling(self):
        a=model.solve([0,4,1,2]); b=model.solve([0,4000,1000,2000]); self.assertEqual(b[0],a[0]*1000); self.assertEqual(b[2],[v*1000 for v in a[2]])
    def test_whole_vs_independent_blocks(self):
        whole=model.solve([5,4,1,0])[0]; local=max(model.solve([5,4])[0],model.solve([1,0])[0]); self.assertGreater(whole,local)
    def test_future_dependence_is_explicit(self):
        prefix=model.solve([0,2]); full=model.solve([0,2,-1]); self.assertNotEqual(prefix[2],full[2][:2]); self.assertNotEqual(prefix[3],full[3][:2])
    def test_invalid_inputs_and_pair(self):
        for y in [[],[1.0]]:
            with self.assertRaises(ValueError): model.solve(y)
        with self.assertRaises(ValueError): model.increment([0,2],[0,2],1,1)
    def test_duplicate_json_refused(self):
        with self.assertRaises(ValueError): record.decode(b'{"x":1,"x":2}')
    def test_nonfinite_json_refused(self):
        with self.assertRaises(ValueError): record.decode(b'{"x":NaN}')
if __name__=='__main__': unittest.main()
