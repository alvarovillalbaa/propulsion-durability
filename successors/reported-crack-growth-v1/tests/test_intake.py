"""Exposed typed-missingness and exact-accounting fixtures; no physical claims."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model


def fixture():
    rows = []
    for i,r in enumerate(['1/2','0','-1/2','-1']):
        fields = {'Nf_cycles': model.cell('100','Nf_cycles')}
        fields.update({k:model.cell(str(n),k) for k,n in zip(model.HEADER[6:11],[10,20,30,40,50],strict=True)})
        rows.append({'record_id':'fixture-'+str(i),'R_exact':r,'first_crack_token':'C','surface_interaction_a':False,
            'posthoc_source_mechanism':'CORNER_NO_A_FLAG','source_fields':fields})
    return rows


class Controls(unittest.TestCase):
    def test_fracture_is_not_a_reach(self):
        x=model.cell('b','N_at_1.0mm');self.assertEqual(x['status'],'FAILED_BEFORE_REACH');self.assertIsNone(x['value_exact'])

    def test_fracture_marker_column_refused(self):
        with self.assertRaises(ValueError):model.cell('b','Nf_cycles')

    def test_equipment_loss_is_separate(self):self.assertEqual(model.cell('d','N_at_1.0mm')['status'],'MEASUREMENT_LOST')
    def test_not_reported_is_not_zero(self):self.assertIsNone(model.cell('---','B_per_cycle')['value_exact'])
    def test_life_lower_bound(self):self.assertEqual(model.cell('>10000000','Nf_cycles')['status'],'REPORTED_LOWER_BOUND')

    def test_lower_bound_threshold_refused(self):
        with self.assertRaises(ValueError):model.cell('>10','N_at_1.0mm')

    def test_interaction_annotation_preserved(self):
        x=model.cell('c>2.50','linear_extent_mm');self.assertEqual(x['value_exact'],'5/2');self.assertTrue(x['not_typical_corner_annotation'])

    def test_annotation_wrong_column_refused(self):
        with self.assertRaises(ValueError):model.cell('c100','Nf_cycles')

    def test_fractional_cycle_refused(self):
        with self.assertRaises(ValueError):model.cell('1.5','N_at_0.1mm')

    def test_nonfinite_refused(self):
        with self.assertRaises(ValueError):model.cell('NaN','B_per_cycle')

    def test_exact_secant(self):
        d=model.build(fixture());self.assertEqual(d['intervals'][0]['surface_secant_mm_per_cycle_exact'],'1/100')

    def test_life_fraction(self):
        d=model.build(fixture());self.assertEqual(d['corner_fractions'][0]['fraction_exact'],'1/10')

    def test_surface_is_not_corner_initiation(self):
        f=fixture();f.append({**f[0],'record_id':'surface','first_crack_token':'S','posthoc_source_mechanism':'SURFACE_FIRST'})
        self.assertEqual(len(model.build(f)['corner_fractions']),4)

    def test_no_fraction_for_life_lower_bound(self):
        f=fixture();f.append({**f[0],'record_id':'lower','source_fields':{**f[0]['source_fields'],'Nf_cycles':model.cell('>10000000','Nf_cycles')}})
        d=model.build(f);self.assertEqual(len(d['corner_fractions']),4)
        self.assertIsNone(next(x for x in d['thresholds'] if x['record_id']=='lower')['fraction_of_reported_failure_life_exact'])

    def test_no_secant_for_lost_measurement(self):
        f=fixture();f[0]['source_fields']['N_at_0.5mm']=model.cell('d','N_at_0.5mm')
        d=model.build(f);self.assertEqual(d['intervals'][1]['status'],'MEASUREMENT_LOST');self.assertIsNone(d['intervals'][1]['delta_cycles_exact'])

    def test_no_secant_after_fracture(self):
        f=fixture();f[0]['source_fields']['N_at_2.5mm']=model.cell('b','N_at_2.5mm')
        self.assertEqual(model.build(f)['intervals'][3]['status'],'FAILED_BEFORE_REACH')


if __name__=='__main__':unittest.main()
