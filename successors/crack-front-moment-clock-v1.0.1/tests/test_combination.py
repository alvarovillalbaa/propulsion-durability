from fractions import Fraction as Q
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import faster_combine, original


class CombinationTests(unittest.TestCase):
    def test_identical_exact_weighted_ordinates(self):
        cases = ((Q(1),), (Q(3, 11), Q(8, 11)), (Q(7, 19), Q(11, 19), Q(1, 19)))
        profiles = [SimpleNamespace(curve=(i, Q(i, 7))) for i in range(3)]
        values = {p.curve: [Q(i * n - 3, i + n + 2) for n in range(43)] for i, p in enumerate(profiles)}
        for weights in cases:
            terms = list(zip(profiles, weights))
            with self.subTest(weights=weights):
                self.assertEqual(faster_combine(terms, range(43), values),
                                 original().combine(terms, range(43), values))


if __name__ == "__main__":
    unittest.main()
