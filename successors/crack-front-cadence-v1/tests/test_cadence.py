from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cadence import age_contrast, forecast, matched_age


def card(h, query, error):
    model = {'width_MAE_mm': [Q(error)] * 2, 'signed_leading_error_mm': Q(0)}
    return {'horizon': h, 'query_cycle': query, 'issue_cycle': query-h, 'elapsed_cycles': h, 'phase_change': False,
            'spatial': model, 'uniform': model,
            'nominal_spatial_minus_uniform_mm': [Q(0)] * 2,
            'bounded_spatial_minus_uniform_mm': [Q(0)] * 2}


class CadenceStudyTest(unittest.TestCase):
    def test_local_and_uniform_only_receive_issue_correction(self):
        local, uniform = forecast((Q(1), Q(3)), (Q(2), Q(6)), (Q(2), Q(-1)), Q(2))
        self.assertEqual(local, [4, 5])
        self.assertEqual(uniform, [5, 4])

    def test_lipschitz_enclosure_respects_nonnegative_MAE(self):
        near, far = card(1, 9, Q(1, 10)), card(3, 9, 1)
        result = age_contrast(near, far, Q(1, 4))
        self.assertEqual(result['age_difference_mm'], [Q(9, 10)] * 2)
        self.assertEqual(result['age_difference_with_reading_error_mm'], [Q(2, 5), Q(5, 4)])

    def test_primary_uses_same_query_on_all_horizons(self):
        rows = [card(1, 3, 10), card(2, 4, 1), card(3, 4, 2), card(1, 4, 1)]
        out = matched_age(rows, (1, 2, 3), (1, 3), Q(1, 4))
        self.assertEqual(out['common_queries'], [4])
        self.assertEqual(out['nominal_far_minus_near_mm'], [1, 1])
        self.assertEqual(out['bounded_age_counts']['higher'], 1)


if __name__ == '__main__':
    unittest.main()
