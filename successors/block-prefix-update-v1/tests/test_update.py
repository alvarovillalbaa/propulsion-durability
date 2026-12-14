from fractions import Fraction as Q
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import score

ARMS = ['origin_forecast', 'persistence', 'reanchored', 'local_linear', 'gain_update', 'half_gain_update']
CARD = {'transients': {'split_100': {'rates': ['1', '2']}}, 'training_last_elapsed': 110}


def block(points):
    return SimpleNamespace(number=1, first_row=0, load=Q(1, 2), points=points)


class PrefixTests(unittest.TestCase):
    def test_exact_boundaries_and_original_clock(self):
        result = score(block([(10, 20), (20, 50), (110, 200), (220, 400)]), CARD, 20, 100, ARMS)
        self.assertEqual((result['prefix_rows'], result['scored_rows'], result['update_elapsed']), (2, 2, 20))
        self.assertEqual(result['prefix_gain'], Q(12, 5))
        self.assertEqual(result['errors']['reanchored']['MAE_mm'], Q(40, 10000))
        self.assertEqual(result['errors']['gain_update']['final_signed_mm'], Q(418, 10000))
        self.assertEqual(result['beyond_training_span'], 1)

    def test_target_changes_affect_scores_and_leave_prefix_fit_fixed(self):
        original = score(block([(10, 20), (100, 13)]), CARD, 20, 100, ARMS)
        changed = score(block([(10, 20), (100, 60)]), CARD, 20, 100, ARMS)
        self.assertNotEqual(original.pop('errors'), changed.pop('errors'))
        self.assertEqual(original, changed)

    def test_missing_observations_and_zero_basis(self):
        self.assertEqual(score(block([(30, 10)]), CARD, 20, 100, ARMS)['status'], 'no_prefix_observation')
        self.assertEqual(score(block([(20, 10)]), CARD, 20, 100, ARMS)['status'], 'no_later_coordinate')
        zero = {**CARD, 'transients': {'split_100': {'rates': ['0', '2']}}}
        result = score(block([(10, 10), (300, 200)]), zero, 20, 100, ARMS)
        self.assertEqual(result['prefix_gain'], 1)
        self.assertFalse(result['gain_identifiable'])
        self.assertEqual(result['errors']['gain_update'], result['errors']['reanchored'])
