from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import audit
import kernel
import record


class MethodsControls(unittest.TestCase):
    def test_schedule_independent_representations(self):
        a = kernel.schedule(record.load(HERE / 'schedule.json'))
        b = audit.plans()
        self.assertEqual([(x, y, z, e - s) for x, y, z, s, e in a], b)

    def test_schedule_missing_block_refused(self):
        d = record.load(HERE / 'schedule.json')
        d['rows'].pop()
        with self.assertRaises(AssertionError):
            kernel.schedule(d)

    def test_schedule_total_refused(self):
        d = record.load(HERE / 'schedule.json')
        d['printed_total_cycles'] += 1
        with self.assertRaises(AssertionError):
            kernel.schedule(d)

    def test_moment_energy_distinction(self):
        self.assertEqual(F(record.load(HERE / 'methods.json')['moment_ratio_R']) ** 2, F(1, 25))

    def test_resolution_not_error_bound(self):
        self.assertIs(record.load(HERE / 'methods.json')['resolution_is_calibrated_error_bound'], False)

    def test_nondecreasing_zero_floor(self):
        e, pair, path = kernel.allowance(list(map(F, [-2, 0, 3])))
        self.assertEqual((e, pair, path), (0, None, list(map(F, [-2, 0, 3]))))

    def test_nonadjacent_sharp_pair(self):
        e, pair, path = kernel.allowance(list(map(F, [3, 2, 1])))
        self.assertEqual((e, pair), (1, [0, 2]))
        self.assertEqual(path, list(map(F, [2, 2, 2])))

    def test_signed_values_retained(self):
        v = [F('-1.1'), F('-1.3'), F('-1.2')]
        e, _, path = kernel.allowance(v)
        self.assertEqual(e, F('0.1'))
        self.assertEqual(path, list(map(F, ['-1.2', '-1.2', '-1.2'])))

    def test_suffix_oracle_exhaustive_grid(self):
        import itertools
        for values in itertools.product(map(F, [-1, 0, 1]), repeat=4):
            e, _, path = kernel.allowance(values)
            brute = max([F(0)] + [a - b for i, a in enumerate(values) for b in values[i + 1:]]) / 2
            self.assertEqual(e, brute)
            self.assertEqual(e, audit.suffix_floor(values))
            self.assertEqual(list(map(str, path)), audit.recover(values, e))

    def test_below_floor_recovery_refused(self):
        with self.assertRaises(AssertionError):
            audit.recover([F(1), F(0)], F('0.49'))

    def test_clock_endpoint_integer_convention(self):
        self.assertEqual(kernel.clock_box([(10, 0, 1, 0, 0, 0), (20, 0, 2, 0, 0, 0)],
            [(1, 0, 0, 0, 10), (2, 0, 0, 10, 20)]), [0, 9])

    def test_clock_empty_intersection(self):
        self.assertIsNone(kernel.clock_box([(0, 0, 1, 0, 0, 0), (40, 0, 2, 0, 0, 0)],
            [(1, 0, 0, 0, 10), (2, 0, 0, 10, 20)]))

    def test_parser_fractional_cycle_refused(self):
        raw = b'a;b;c;d;e;f;\n1.5 0.3 1 0 0 0\n'
        with self.assertRaises(AssertionError):
            audit.parse(raw)

    def test_parser_duplicate_cycle_refused(self):
        raw = b'a;b;c;d;e;f;\n10 0.3 1 0 0 0\n10 0.3 1 0 0 0\n'
        with self.assertRaises(AssertionError):
            audit.parse(raw)

    def test_parser_noncontiguous_block_refused(self):
        raw = b'a;b;c;d;e;f;\n10 0.3 1 0 0 0\n20 0.3 2 0 0 0\n30 0.3 1 0 0 0\n'
        with self.assertRaises(AssertionError):
            audit.parse(raw)

    def test_absent_slots_not_zero_observations_of_growth(self):
        plans = kernel.schedule(record.load(HERE / 'schedule.json'))
        d = kernel.analyze('fixture', [(10, F('.305'), 1, F(-1), F(0), F(0))], plans)
        self.assertEqual(len(d['slots']), 26)
        self.assertEqual(d['slots'][-1]['status'], 'ABSENT_IN_ADMITTED_FILE')
        self.assertIsNone(d['slots'][-1]['first_source_N'])


if __name__ == '__main__':
    unittest.main()
