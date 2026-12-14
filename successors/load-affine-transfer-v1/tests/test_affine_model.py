from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from affine_fit import model_rows
from affine_source import HERE, Q_LOW, SCALE, inherited, inputs


class AffineTransferTests(unittest.TestCase):
    def test_negative_offset_and_zero_factor_use_one_target_anchor(self):
        layout = {'variables':['E','r0','r1','train_start','test_start'],
                  'groups':[{'variable':'r0'},{'variable':'r1'}]}
        rows = [{'block_id':'a','coefficients':{'train_start':1,'r1':3,'E':-2},'bound':Q(5)},
                {'left_block':'b','coefficients':{'test_start':1,'r0':-1,'r1':-2},'bound':Q(-2)},
                {'coefficients':{'r0':1,'r1':-1},'bound':Q(0)}]
        names,new = model_rows(layout,rows,{'a':'train','b':'test'},'train','test',Q(1))
        self.assertEqual(names,layout['variables']+[SCALE,Q_LOW])
        self.assertEqual(new[0]['coefficients'],{'train_start':1,'r1':3,SCALE:-7})
        self.assertEqual(new[0]['bound'],Q(0))
        self.assertEqual(new[1]['coefficients'],{'test_start':1,'r0':2,'r1':-2,Q_LOW:-3})
        self.assertEqual(new[2],rows[2])
        for factor,base in ((Q(2),Q(3)),(Q(0),Q(3))):
            u = (factor*Q(2),factor*Q(5))
            offset = base-u[0]
            point = {'test_start':Q(4),'r0':u[0],'r1':u[1],Q_LOW:base}
            direct = 4-(u[0]+offset)-2*(u[1]+offset)
            self.assertEqual(sum(v*point[n] for n,v in new[1]['coefficients'].items()),direct)

    def test_open_all_original_roles_and_observations(self):
        record = inherited.parent()
        protocol = record.load(HERE/'protocol.json')
        study,_,_,_,blocks,_,layout = inputs(protocol)
        self.assertEqual(len(study['cases']),40)
        self.assertEqual(len(layout['groups']),8)
        self.assertEqual(len(blocks),46)
        self.assertEqual(sum(len(b['points']) for b in blocks),16777)

    def test_modified_parent_is_refused(self):
        record = inherited.parent()
        protocol = record.load(HERE/'protocol.json')
        pins = protocol['source_files_sha256']
        pins[next(iter(pins))] = '0'*64
        with self.assertRaisesRegex(ValueError,'bound multiplicative result'):
            inputs(protocol)
