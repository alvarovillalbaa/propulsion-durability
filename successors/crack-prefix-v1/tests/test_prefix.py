"""T2 exposed algebra, chronology and future-isolation fixtures."""
import copy
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import model


def payload(n1=10,n2=20):
    return {'schema':'crack-prefix/1','units':{'surface_coordinate':'mm','cycles':'cycle'},'events':[
        {'surface_c_mm_exact':'1/10','cycles_exact':str(n1)},{'surface_c_mm_exact':'1/5','cycles_exact':str(n2)}]}


def row():
    return {'record_id':'fixture','Nf':999,'source_fields':{'N_at_0.1mm':{'status':'REPORTED_VALUE','value_exact':'10'},
        'N_at_0.2mm':{'status':'REPORTED_VALUE','value_exact':'20'}}}


class Controls(unittest.TestCase):
    def test_linear_timing(self):self.assertEqual(model.predict(payload(),model.ARMS[0],'1/2')['reach_cycles'],['50','50'])

    def test_log_factor_bounds(self):
        from decimal import Decimal,localcontext
        with localcontext() as c:
            c.prec=100;l,h=model.factor(model.ARMS[1],'1/2');expected=Decimal('2.5').ln()/Decimal(2).ln()
            self.assertLessEqual(Decimal(l.numerator)/Decimal(l.denominator),expected);self.assertGreaterEqual(Decimal(h.numerator)/Decimal(h.denominator),expected)

    def test_logarithm_identity(self):self.assertEqual(model.log(Q(1)),[0,0])

    def test_logarithm_domain_refused(self):
        with self.assertRaises(ValueError):model.log(Q(0))

    def test_epoch_translation(self):
        for arm in model.ARMS:
            a=model.predict(payload(),arm,'1');b=model.predict(payload(1000010,1000020),arm,'1')
            self.assertEqual(a['elapsed_cycles'],b['elapsed_cycles']);self.assertEqual([Q(y)-Q(x) for x,y in zip(a['reach_cycles'],b['reach_cycles'])],[1000000]*2)

    def test_life_field_refused(self):
        p=payload();p['Nf']=100
        with self.assertRaises(ValueError):model.predict(p,model.ARMS[0],'1')

    def test_mechanism_field_refused(self):
        p=payload();p['events'][0]['first_crack']='C'
        with self.assertRaises(ValueError):model.checked_prefix(p)

    def test_wrong_units_refused(self):
        p=payload();p['units']['surface_coordinate']='m'
        with self.assertRaises(ValueError):model.checked_prefix(p)

    def test_zero_interval_refused(self):
        with self.assertRaises(ValueError):model.checked_prefix(payload(20,20))

    def test_reverse_time_refused(self):
        with self.assertRaises(ValueError):model.checked_prefix(payload(21,20))

    def test_fractional_cycles_refused(self):
        p=payload();p['events'][0]['cycles_exact']='1/2'
        with self.assertRaises(ValueError):model.checked_prefix(p)

    def test_unregistered_target_refused(self):
        with self.assertRaises(ValueError):model.predict(payload(),model.ARMS[0],'3')

    def test_future_life_cannot_change_prefix(self):
        r=row();other=copy.deepcopy(r);other.update(Nf=1,first_crack='aS',future_reaches=[1,2,3])
        self.assertEqual(model.make_prefix(r),model.make_prefix(other))

    def test_missing_prefix_abstains(self):
        r=row();r['source_fields']['N_at_0.2mm']['status']='MEASUREMENT_LOST';self.assertIsNone(model.make_prefix(r))

    def test_total_normalizer_can_hide_error(self):
        p=model.predict(payload(890,900),model.ARMS[0],'1/2');e=model.evaluate(p,{'status':'REPORTED_VALUE','value_exact':'1000'},None)
        self.assertEqual(e['total_diagnostic'],'WITHIN_10_PERCENT');self.assertEqual(e['elapsed_diagnostic'],'OUTSIDE_10_PERCENT')

    def test_fracture_has_no_point_error(self):
        p=model.predict(payload(),model.ARMS[0],'1/2');e=model.evaluate(p,{'status':'FAILED_BEFORE_REACH'},{'status':'REPORTED_VALUE','value_exact':'45'})
        self.assertEqual(e['fracture_order'],'AFTER_REPORTED_FRACTURE_UNSCORED');self.assertIsNone(e['error_cycles'])

    def test_fracture_ordinal_conflict(self):
        p=model.predict(payload(),model.ARMS[0],'1/2');e=model.evaluate(p,{'status':'FAILED_BEFORE_REACH'},{'status':'REPORTED_VALUE','value_exact':'55'})
        self.assertEqual(e['fracture_order'],'BEFORE_REPORTED_FRACTURE_CONFLICT')

    def test_tied_printed_cycle_unresolved(self):
        p=model.predict(payload(),model.ARMS[0],'1/2');e=model.evaluate(p,{'status':'FAILED_BEFORE_REACH'},{'status':'REPORTED_VALUE','value_exact':'50'})
        self.assertEqual(e['fracture_order'],'SAME_PRINTED_CYCLE_UNRESOLVED')

    def test_lost_outcome_unscored(self):
        p=model.predict(payload(),model.ARMS[0],'1/2');e=model.evaluate(p,{'status':'MEASUREMENT_LOST'},None)
        self.assertEqual(e['status'],'MEASUREMENT_LOST_UNSCORED');self.assertIsNone(e['error_cycles'])

    def test_inclusive_diagnostic(self):self.assertEqual(model.diagnostic([Q(1,10)]*2),'WITHIN_10_PERCENT')


if __name__=='__main__':unittest.main()
