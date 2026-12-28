"""T2 authored mechanics/inverse-observation fixtures;no campaign data."""

import sys
import unittest
from pathlib import Path
from fractions import Fraction as F

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import mechanics as m


def hypotheses():
    return [{'hypothesis_id':kind+'_'+area,**m.force_box('40',width,'.118',kind,'.1')} for area,width in [('gauge','.25'),('grip','.50')] for kind in m.KINDS]


class MechanicsControls(unittest.TestCase):
    def test_mean_and_amplitude_to_peak(self):
        self.assertEqual(m.peak_multiplier('mean','.1'),F(20,11));self.assertEqual(m.peak_multiplier('amplitude','.1'),F(20,9))

    def test_nominal_geometry_and_peak_force(self):
        b=m.force_box('40','.25','.118','maximum','.1');self.assertEqual(F(b['nominal_area_in2']),F(59,2000));self.assertEqual(F(b['bounds']['maximum_lbf'][0]),1180)

    def test_lbf_conversion_exact(self):self.assertEqual(m.LBF_TO_N,F('4.4482216152605'))

    def test_force_mean_range_and_ratio_identities(self):
        b=m.force_box('40','.25','.118','mean','.1','.01','.05')['bounds']
        for j in (0,1):
            high,low,mean,amplitude=[F(b[k+'_N'][j]) for k in ('maximum','minimum','mean','amplitude')]
            self.assertEqual(low/high,F(1,10));self.assertEqual(mean,(high+low)/2);self.assertEqual(amplitude,(high-low)/2)

    def test_grip_area_doubles_forces(self):
        a=m.force_box('40','.25','.118','mean','.1');b=m.force_box('40','.50','.118','mean','.1')
        self.assertEqual(F(b['bounds']['maximum_N'][0]),2*F(a['bounds']['maximum_N'][0]))

    def test_known_gauge_separation_tenth(self):
        result=m.discrimination(hypotheses()[:3],['0','.05','.1']);self.assertEqual(F(result['critical_relative_force_reading_error']),F(1,10))
        self.assertTrue(result['error_budget_checks'][1]['all_hypotheses_separated']);self.assertFalse(result['error_budget_checks'][2]['all_hypotheses_separated'])

    def test_two_sections_separation_twenty_first(self):
        result=m.discrimination(hypotheses(),['.02','.05']);self.assertEqual(F(result['critical_relative_force_reading_error']),F(1,21))
        self.assertTrue(result['error_budget_checks'][0]['all_hypotheses_separated']);self.assertFalse(result['error_budget_checks'][1]['all_hypotheses_separated'])

    def test_ambiguity_witness_admitted_by_both(self):
        boxes=hypotheses();by_id={b['hypothesis_id']:b for b in boxes};result=m.discrimination(boxes,['.05'])
        for pair in result['error_budget_checks'][0]['ambiguities']:
            value=F(pair['measurement_witness_N'])
            for key in ('left','right'):
                lo,hi=m.observation_band(by_id[pair[key]],'.05');self.assertLessEqual(lo,value);self.assertGreaterEqual(hi,value)

    def test_rounding_and_area_error_widen_and_reduce_separation(self):
        exact=hypotheses();wide=[{'hypothesis_id':b['hypothesis_id'],**m.force_box('40','.25' if b['hypothesis_id'].endswith('gauge') else '.5','.118',b['hypothesis_id'].split('_')[0],'.1','.01','.05')} for b in exact]
        for a,b in zip(exact,wide):self.assertLess(F(b['bounds']['maximum_N'][0]),F(a['bounds']['maximum_N'][0]));self.assertGreater(F(b['bounds']['maximum_N'][1]),F(a['bounds']['maximum_N'][1]))
        self.assertLess(F(m.discrimination(wide,['0'])['critical_relative_force_reading_error']),F(1,21))

    def test_initial_overlap_has_no_zero_error_guarantee(self):
        a={'hypothesis_id':'a','bounds':{'maximum_N':['1','3']}};b={'hypothesis_id':'b','bounds':{'maximum_N':['2','4']}}
        result=m.discrimination([a,b],['0']);self.assertEqual(result['critical_relative_force_reading_error'],'0');self.assertFalse(result['error_budget_checks'][0]['all_hypotheses_separated'])

    def test_common_stress_scale_preserves_critical_relative_error(self):
        a=hypotheses();b=[{'hypothesis_id':v['hypothesis_id'],'bounds':{'maximum_N':[str(7*F(x)) for x in v['bounds']['maximum_N']]}} for v in a]
        self.assertEqual(m.discrimination(a,['0'])['critical_relative_force_reading_error'],m.discrimination(b,['0'])['critical_relative_force_reading_error'])

    def test_invalid_domains_refused(self):
        for args in [('0','.25','.118','mean','.1'),('40','0','.118','mean','.1'),('40','.25','.118','mean','1'),('40','.25','.118','mean','-.1'),('40','.25','.118','bad','.1'),('40','.25','.118','mean','.1','1')]:
            with self.assertRaises(ValueError):m.force_box(*args)
        with self.assertRaises(ValueError):m.discrimination(hypotheses(),['1'])


if __name__=='__main__':unittest.main()
