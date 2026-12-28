from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from joint import bounds


class JointReadingTests(unittest.TestCase):
    def test_one_shared_ordinate_prevents_independent_extremes(self):
        data=bounds([(Q(0),Q(0)),(Q(0),Q(2)),(Q(2),Q(2))],[Q(0),Q(0)],[Q(2),Q(2)])
        self.assertEqual(data['lower']['MAE_difference_mm'],0)
        self.assertEqual(data['upper']['MAE_difference_mm'],0)

    def test_an_interior_breakpoint_is_a_true_vertex(self):
        data=bounds([(Q(0),Q(0)),(Q(0),Q(2)),(Q(2),Q(2))],[Q(1),Q(1)],[Q(0),Q(0)])
        self.assertEqual(data['lower']['MAE_difference_mm'],-1)
        self.assertEqual(data['lower']['attaining_ordinates_mm'],(0,1,2))
        self.assertEqual(data['upper']['MAE_difference_mm'],0)


if __name__=='__main__':
    unittest.main()
