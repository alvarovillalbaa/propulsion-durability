"""Dyadic key parsing on the observed serialization boundary."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_audit import decode


class DecoderTests(unittest.TestCase):
    def test_two_fractional_coordinates(self):
        self.assertEqual(decode("DEM_02|163/452|25/8/15/4|independent",Q(5)),
                         ("DEM_02",(163,452),(Q(25,8),Q(15,4)),False))

    def test_integer_and_fractional_coordinate(self):
        self.assertEqual(decode("DEM_02|163/452|0/-5/2|independent",Q(5))[2],(Q(0),Q(-5,2)))

    def test_nondyadic_coordinate_is_refused(self):
        with self.assertRaises(ValueError):
            decode("DEM_02|163/452|5/3/0|independent",Q(5))
