"""Exact authored controls before solving any source margin."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import bounds
import record
import study


class MarginTest(unittest.TestCase):
    def test_parent_values_and_scope_admit(self):
        closed,opened=record.parents()
        self.assertEqual(len(closed['cases']),4)
        self.assertTrue(all(not row['attained'] for row in opened['cases']))

    def test_bridge_matrix_fixes_midpoint_at_half(self):
        rows=[{'row_id':'G:z0:L','kind':'BRIDGE_LOWER','coefficients':{'z0':Q(1),'z1':Q(-1),'r0':Q(2)},'bound':Q(5)},
            {'row_id':'G:z0:U','kind':'BRIDGE_UPPER','coefficients':{'z0':Q(-1),'z1':Q(1),'r1':Q(-2)},'bound':Q(-5)}]
        lo,hi=study.trimmed_rows(rows,Q(1,2))
        self.assertEqual(lo['coefficients'],{'z0':1,'z1':-1,'r0':1,'r1':1})
        self.assertEqual(hi['coefficients'],{n:-x for n,x in lo['coefficients'].items()})
        self.assertEqual(lo['bound'],-hi['bound'])

    def test_fraction_preserves_equal_rate_constraint(self):
        rows=[{'row_id':'G:z0:L','kind':'BRIDGE_LOWER','coefficients':{'r0':Q(2),'z0':Q(1)},'bound':Q(0)},
            {'row_id':'G:z0:U','kind':'BRIDGE_UPPER','coefficients':{'r0':Q(-2),'z0':Q(-1)},'bound':Q(0)}]
        self.assertEqual(study.trimmed_rows(rows,Q(1,7)),rows)

    def test_literal_margin_endpoints_included(self):
        row={'gap_lower_N':10,'gap_upper_N':30,'chosen_switch_N':Q(15)}
        self.assertTrue(study.in_trim(row,Q(1,4)))
        self.assertFalse(study.in_trim(row,Q(1,4)+Q(1,10**12)))
        self.assertTrue(study.in_trim({**row,'chosen_switch_N':Q(20)},Q(1,2)))

    def test_analytic_zero_and_half(self):
        g={'old_allowance_mm':2,'seed_allowance_mm':6,'opposite_margin_mm':Q(1,2),
            'edge_dual_weight':Q(1,4),'off_face_loss_factor':Q(3),'largest_jump_ratio':Q(2)}
        self.assertEqual(bounds.interval(g,0),(2,2))
        self.assertEqual(bounds.interval(g,Q(1,2)),(2+Q(1,14),6))
        lo,hi=bounds.interval(g,Q(1,100))
        self.assertTrue(2<lo<hi<6)
        with self.assertRaisesRegex(ValueError,'margin'):
            bounds.interval(g,Q(3,4))


if __name__=='__main__':
    unittest.main()
