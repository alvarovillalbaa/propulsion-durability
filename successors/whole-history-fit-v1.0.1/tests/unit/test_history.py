"""T1 mathematical identities and T2 authored histories;no source cohort execution."""
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

STAGE=Path(__file__).resolve().parents[2];sys.path.insert(0,str(STAGE))
import history_model as model
import history_shape as shape
import history_check_math as check
import history_audit as audit
import history_records as record

SETTINGS={'budget_quantum_cycles':'1/64','oracle_node_cap':20000,'oracle_depth_cap':60,'fit_iteration_cap':48,'error_gap_cycles':'1'}

class HistoryControls(unittest.TestCase):
    def test_bounded_budget_grid(self):
        value=Q(100)+Q(1,10**5000);budget=model.trial_budget(value,SETTINGS)
        self.assertEqual(budget,Q(100));self.assertTrue(value-budget<Q(1,64))
    def test_closure_left(self):self.assertEqual([a for a,b in shape.point(0)],[0,1,1,1,1])
    def test_closure_right(self):self.assertEqual([a for a,b in shape.point(1)],[0,0,0,0,1])
    def test_log_limit(self):
        boxes=shape.point(Q(1,2));check.enclosed_shape(record.pack(boxes),Q(1,2),Q(1,2));self.assertEqual(boxes[2],(Q(1,2),Q(1,2)))
    def test_near_log_limit(self):
        for sign in [-1,1]:
            u=Q(1,2)+sign*Q(1,10**150);check.enclosed_shape(record.pack(shape.point(u)),u,u)
    def test_monotone_enclosure(self):
        a,b=Q(1,7),Q(6,7);fs=shape.box(a,b);check.enclosed_shape(record.pack(fs),a,b)
        for u in [a,Q(1,2),b]:
            for (l,r),(x,y) in zip(fs,shape.point(u),strict=True):self.assertLessEqual(l,x);self.assertLessEqual(y,r)
    def test_invariant_exclusion(self):
        ns=list(map(Q,[1000,2000,5500,10000,25000]));proof=model.invariant(ns,Q(1));self.assertIsNotNone(proof)
        proof=record.pack({'budget_cycles':Q(1),**proof});counts=Counter();audit.lower_check(proof,ns,Q(1),counts);self.assertEqual(counts['scaled_increment_exclusions'],1)
    def test_linear_strict_and_equal(self):
        ns=list(map(Q,[1000,2000,5000,10000,25000]));lo,hi=model.bounds(ns,0);fs=shape.point(Q(5,6))
        self.assertEqual(model.linear_box(lo,hi,fs,True)['kind'],'FEASIBLE');hi[1]-=1
        self.assertNotEqual(model.linear_box(lo,hi,fs,False)['kind'],'FEASIBLE')
    def test_finite_closure_approximation(self):
        ns=list(map(Q,[0,100,101,102,103]));obj={'u':Q(0),'offset_cycles':Q(0),'span_cycles':Q(203,2)}
        witness=model.finite_witness(ns,obj,Q(3,2),Q(1,16));self.assertTrue(0<witness['u']<1);self.assertLessEqual(witness['error_upper_cycles'],Q(25,16))
    def test_global_nonzero_bracket(self):
        ns=list(map(Q,[1000,2000,5500,10000,25000]));fit=model.fit(ns,SETTINGS);lo,hi=fit['minimum_error_interval_cycles']
        self.assertTrue(0<lo<=hi);self.assertLessEqual(hi-lo,1);counts=Counter()
        audit.lower_check(record.pack(fit['lower_proof']),ns,lo,counts);audit.upper_check(record.pack(fit['witness']),ns,hi,counts)
    def test_lower_cover_gap_rejected(self):
        ns=list(map(Q,[1000,2000,5500,10000,25000]));proof={'kind':'PARAMETER_COVER','budget_cycles':'1','domain':record.pack(model.domain(ns,Q(1))),'leaves':[]}
        with self.assertRaises(AssertionError):audit.lower_check(proof,ns,Q(1),Counter())

def integer_control(s,offset):
    def run(self):
        z=Q(5)**s;u=z/(1+z);fs=shape.point(u);ns=[offset+Q(24000)*a for a,b in fs]
        self.assertTrue(all(a==b for a,b in fs));self.assertIsNone(model.invariant(ns,0));self.assertEqual(model.domain(ns,0),(u,u))
        fit=model.fit(ns,SETTINGS);self.assertEqual(fit['status'],'EXACT_REPORTED_COORDINATE_FIT');self.assertEqual(fit['minimum_error_interval_cycles'],[0,0])
        audit.upper_check(record.pack(fit['witness']),ns,Q(0),Counter());check.enclosed_shape(record.pack(fs),u,u)
    return run

for number,(s,offset) in enumerate((s,offset) for s in [-5,-4,-3,-2,-1,1,2,3,4,5] for offset in [Q(0),Q(1000)]):
    setattr(HistoryControls,'test_integer_family_'+str(number).zfill(2),integer_control(s,offset))

if __name__=='__main__':unittest.main()
