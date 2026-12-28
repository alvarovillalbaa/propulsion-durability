from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scale_fit import OBJECTIVE, fixed_model, scaled_face
from scale_source import HERE, inherited, reopen


class RateScaleTests(unittest.TestCase):
    def test_one_multiplier_explains_a_controlled_twofold_difference(self):
        record = inherited.parent()
        model,simplex = (record.margin.ancestor(n) for n in ('model','simplex'))
        linear = record.module('_scale_test_linear',record.PRIOR_KERNEL/'linear.py')
        layout = {'variables':['E','r0'],'blocks':[]}
        # Fix the training optimum at zero error. The two profiles' rates
        # must be exactly 2 and 4 respectively to attain zero coordinate error.
        rows = [{'row_id':name,'block_id':block,'coefficients':coef,'bound':Q(rhs)}
                for name,block,coef,rhs in [
                    ('train-upper','A',{'r0':Q(1),'E':Q(-2)},2),
                    ('train-lower','A',{'r0':Q(-1)},-2),
                    ('test-upper','B',{'r0':Q(1),'E':Q(-2)},4),
                    ('test-lower','B',{'r0':Q(-1)},-4)]]
        blocks = {'A':'train','B':'test'}
        for variables,constraints in (
            fixed_model(layout,rows,blocks,'test',{'r0':Q(2)}),
            scaled_face(layout,rows,blocks,'train',Q(0)),
        ):
            basis = linear.propose(simplex,constraints,variables,OBJECTIVE,'float','1e-10',False,100)
            witness,_ = linear.reconstruct(model,variables,constraints,OBJECTIVE,basis)
            self.assertEqual((witness['E'],witness['scale']),(Q(0),Q(2)))

    def test_source_reopens_both_complete_specimens(self):
        protocol = inherited.parent().load(HERE/'protocol.json')
        accepted,single,_,ledger,blocks,_ = reopen(protocol)
        self.assertEqual(len(accepted['cases']),40)
        self.assertEqual(len(single),40)
        self.assertEqual(len(ledger),52)
        self.assertEqual(sum(len(b['points']) for b in blocks),16777)
