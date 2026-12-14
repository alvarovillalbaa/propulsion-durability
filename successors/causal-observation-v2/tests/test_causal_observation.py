"""T2: source-bound synthetic observation clocks, identities and causal views."""

from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from propulsion_durability.data import generate_unit, observe as legacy_observe
from propulsion_durability.models import ARMS, predict as legacy_predict
from causal_observation import observe, predict


ROOT = Path(__file__).resolve().parents[3]


class CausalObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((ROOT/"examples/model.json").read_text())
        cls.unit = generate_unit(1048, "evaluation")

    def test_complete_views_preserve_all_five_original_equations(self):
        for cutoff in (600, 1800, 3600):
            view = observe(self.unit, cutoff)
            for arm in ARMS:
                original = legacy_predict(self.model, legacy_observe(self.unit, cutoff), arm)
                result = predict(self.model, view, arm)
                for key, value in original.items():
                    if key != "schema":
                        self.assertEqual(result[key], value)
                self.assertEqual(result["maintenance_authority"], "none")

    def test_missing_samples_and_irregular_timestamps_abstain(self):
        view = observe(self.unit, 1800)
        missing = deepcopy(view)
        missing["samples"] = missing["samples"][::2]
        result = predict(self.model, missing, "hybrid")
        self.assertEqual(result["status"], "abstain")
        self.assertEqual(result["reason"], "missing_cadence_samples")
        self.assertNotIn("rul_s", result)
        for time in (61, 0, True, 10**400):
            bad = deepcopy(view)
            bad["samples"][1]["time_s"] = time
            self.assertEqual(predict(self.model, bad, "hybrid")["status"], "abstain")

    def test_configuration_units_sampling_and_unsupported_cutoff(self):
        view = observe(self.unit, 600)
        changes = [lambda v: v.update(configuration="unrelated-hot-section"),
                   lambda v: v["units"].update(power_W="kW"),
                   lambda v: v["sampling"].update(interval_s=120),
                   lambda v: v["sampling"].update(synchronization_error_s=False)]
        for change in changes:
            bad = deepcopy(view)
            change(bad)
            self.assertEqual(predict(self.model, bad, "trend")["status"], "abstain")
        self.assertEqual(predict(self.model, observe(self.unit, 720), "hybrid")["reason"],
                         "unsupported_calibration_cutoff")

    def test_legacy_observations_require_explicit_clock_and_units(self):
        old = legacy_observe(self.unit, 600)
        result = predict(self.model, old, "hybrid")
        self.assertEqual(result["reason"], "missing_or_unknown_observation_contract")
        self.assertEqual(result["status"], "abstain")

    def test_future_values_event_labels_and_future_maintenance_are_not_read(self):
        future = deepcopy(self.unit)
        for row in future["samples"]:
            if row["time_s"] > 600:
                row.update(vibration_m_s2=float("nan"), power_W=None, true_temperature_K="hidden")
        future["event"] = {"type": "unknown", "time_s": "not a feature"}
        future["maintenance"] = [{"type": "replacement", "time_s": 1200}]
        self.assertEqual(observe(self.unit, 600), observe(future, 600))
        for arm in ARMS:
            self.assertEqual(predict(self.model, observe(self.unit, 600), arm),
                             predict(self.model, observe(future, 600), arm))

    def test_unknown_maintenance_time_cannot_be_treated_as_causal_clearance(self):
        unit = deepcopy(self.unit)
        unit["maintenance"] = [{"type": "unknown"}]
        self.assertEqual(predict(self.model, observe(unit, 600), "hybrid")["reason"],
                         "unresolved_maintenance")

    def test_latent_truth_and_unknown_view_fields_cannot_enter_prediction(self):
        view = observe(self.unit, 600)
        self.assertNotIn("event", view)
        self.assertTrue(all("true_temperature_K" not in r for r in view["samples"]))
        bad = deepcopy(view)
        bad["event"] = self.unit["event"]
        self.assertEqual(predict(self.model, bad, "hybrid")["status"], "abstain")
        bad = deepcopy(view)
        bad["samples"][0]["latent_rate"] = .001
        self.assertEqual(predict(self.model, bad, "hybrid")["status"], "abstain")

    def test_missing_faults_identity_and_mechanism_abstain_for_every_arm(self):
        for fault in ("missing_vibration", "unknown_maintenance", "replaced_component",
                      "unknown_mechanism", "ood_load"):
            for arm in ARMS:
                self.assertEqual(predict(self.model, observe(self.unit, 600, fault), arm)["status"], "abstain")

    def test_nonfinite_or_boolean_sensor_values_never_emit_invalid_json(self):
        for value in (float("nan"), float("inf"), True, -1):
            view = observe(self.unit, 600)
            view["samples"][0]["power_W"] = value
            result = predict(self.model, view, "hybrid")
            self.assertEqual(result["status"], "abstain")
            json.dumps(result, allow_nan=False)
        view = observe(self.unit, 600)
        view["cutoff_s"] = float("nan")
        result = predict(self.model, view, "hybrid")
        self.assertIsNone(result["cutoff_s"])
        self.assertIsNone(result["input_binding"]["observation_sha256"])
        json.dumps(result, allow_nan=False)

    def test_model_identity_and_calibration_parameters_bind_results(self):
        view = observe(self.unit, 600)
        original = deepcopy(self.model)
        a = predict(self.model, view, "hybrid")
        changed = deepcopy(self.model)
        changed["stress_rate_s_inv"] *= 2
        b = predict(changed, view, "hybrid")
        self.assertNotEqual(a["input_binding"]["model_sha256"], b["input_binding"]["model_sha256"])
        self.assertEqual(self.model, original)
        for change in (lambda m: m["interval_radius_s"].update(hybrid=-1),
                       lambda m: m.update(lifetime_s=float("inf")),
                       lambda m: m["calibration_ids"].append(m["train_ids"][0])):
            model = deepcopy(self.model)
            change(model)
            with self.assertRaises(ValueError):
                predict(model, view, "hybrid")

    def test_legacy_source_change_is_not_silently_accepted(self):
        with patch("causal_observation.LEGACY_SHA256", {"data.py": "0"*64}):
            with self.assertRaises(ValueError):
                predict(self.model, observe(self.unit, 600), "hybrid")

    def test_input_records_are_not_mutated(self):
        unit = deepcopy(self.unit)
        before = deepcopy(unit)
        view = observe(unit, 600)
        view_before = deepcopy(view)
        predict(self.model, view, "hybrid")
        self.assertEqual(unit, before)
        self.assertEqual(view, view_before)


if __name__ == "__main__":
    unittest.main()
