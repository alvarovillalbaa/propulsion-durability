"""Controls for training-error substitution and a fixed-rate held-out optimum."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from transfer import frozen_alignment, restrict
from verify_transfer import check_profile, fixed_support


class TransferControls(unittest.TestCase):
    def test_training_error_changes_rhs_and_preserves_other_rows(self):
        row = {'block_id':'a','coefficients':{'E':Q(-2),'z':Q(1)},'bound':Q(-1)}
        self.assertEqual(restrict(row,'train',Q(3,4),{'a':'train'}),
                         {'block_id':'a','coefficients':{'z':Q(1)},'bound':Q(1,2)})
        self.assertEqual(restrict(row,'train',Q(3,4),{'a':'test'}),row)

    def test_exact_transfer_of_constant_coordinate(self):
        blocks = [{'block_id':'b0','gamma':Q(1,3),'points':[(0,0,0),(1,1000,10000)]},
                  {'block_id':'b1','gamma':Q(2,3),'points':[(2,2000,20000),(3,3000,30000)]}]
        rates = {Q(1,3):Q(0),Q(2,3):Q(0)}
        t = Q(1,2)
        result = frozen_alignment(blocks,rates,t)
        e = result['minimum_mm']
        self.assertEqual(e,Q(3,2))
        n,m,gaps = check_profile(blocks,rates,t,result['block_starts_mm'],e)
        self.assertEqual((n,m),(4,1))
        fixed_support(blocks,rates,e,result['binding_pair'],gaps)
        with self.assertRaisesRegex(ValueError,'lower certificate'):
            fixed_support(blocks,rates,e-Q(1,100),result['binding_pair'],gaps)


if __name__=='__main__':
    unittest.main()
