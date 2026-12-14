from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from independent import fit_check
from run import Block, predict, score, train
sys.path.pop(0)


class BlockTransfer(unittest.TestCase):
    def test_recover_both_rates_and_use_only_test_anchor(self):
        load = Q(1, 2)
        training = Block(1, load, 0, 10, 100, [(3, 6), (5, 10), (8, 13)])
        card = train([training], [5])[str(load)]
        self.assertEqual(card['transients']['split_5']['rates'], [2, 1])
        self.assertEqual(predict(card, 8, [5])['split_5'], 13)
        target = Block(1, load, 0, 30, 1000, [(3, 6), (5, 10), (8, 13)])
        self.assertEqual(score(target, card, [5])['errors']['split_5']['MAE_mm'], 0)
        changed = target._replace(points=[(3, 106), (5, -100), (8, 13)])
        self.assertGreater(score(changed, card, [5])['errors']['split_5']['MAE_mm'], 0)
        self.assertEqual(predict(card, 8, [5])['split_5'], 13)

    def test_rank_deficient_short_blocks_keep_baseline(self):
        load = Q(1, 2)
        short = Block(1, load, 0, 10, 100, [(3, 6), (4, 8)])
        card = train([short], [5])[str(load)]
        self.assertEqual(card['transients']['split_5'], {'rates': [2, 2], 'both_rates_identified': False})
        self.assertEqual(predict(card, 10, [5]), {'persistence': 0, 'constant': 20, 'split_5': 20})
        fit_check([[(10, load, 100), (13, load, 106), (14, load, 108)]], card, [5])

    def test_negative_measurements_keep_the_constraint_active(self):
        load = Q(1, 2)
        rows = [(10, load, 100), (12, load, 98), (17, load, 95)]
        falling = Block(1, load, 0, 10, 100, [(2, -2), (7, -5)])
        card = train([falling], [5])[str(load)]
        self.assertEqual(card['transients']['split_5']['rates'], [0, 0])
        fit_check([rows], card, [5])
