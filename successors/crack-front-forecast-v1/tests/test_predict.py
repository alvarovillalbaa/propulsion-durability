from fractions import Fraction as Q
import unittest

from predict import Profile, predictions


def records(values):
    return [Profile(10 * n, None, Q(value)) for n, value in enumerate(values, 1)]


class PredictTests(unittest.TestCase):
    def test_both_shapes_deliver_same_mean(self):
        target, donor = records([1, 5]), records([2, 4, 8])
        result, info = predictions(target, 30, donor, 3)
        self.assertEqual(info["phase_multiplier"], 2)
        self.assertEqual(result["donor_spatial"].width_mean(), 9)
        self.assertEqual(result["donor_uniform"].width_mean(), 9)
        self.assertEqual(result["phase_spatial"].width_mean(), 13)
        self.assertEqual(result["phase_uniform"].width_mean(), 13)

    def test_multiplier_is_reset_for_transition_and_new_phase(self):
        target, donor = records([1, 5, 8, 10]), records([2, 4, 8, 11, 16])
        _, info = predictions(target[:3], 40, donor, 3)
        self.assertEqual((info["phase"], info["phase_multiplier"], info["phase_multiplier_learned"]), ("transition", 1, False))
        _, info = predictions(target, 50, donor, 3)
        self.assertEqual((info["phase"], info["phase_multiplier"]), ("higher_load", 1))

    def test_no_second_target_observation_means_no_secant(self):
        result, _ = predictions(records([1]), 20, records([1, 3]), 4)
        self.assertNotIn("target_secant", result)

    def test_secant_uses_query_distance(self):
        result, _ = predictions(records([3, 7]), 35, records([5, 8, 11]), 4)
        self.assertEqual(result["target_secant"].width_mean(), 13)
