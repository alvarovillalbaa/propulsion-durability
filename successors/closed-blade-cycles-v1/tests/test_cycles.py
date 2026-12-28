from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest

import closed_blade_cycles as model

HERE = Path(__file__).resolve().parent


def histogram(values):
    return Counter((c["range_Pa"], c["mean_stress_Pa"]) for c in model.rainflow_closed(values)["cycles"])


class CountingTests(unittest.TestCase):
    def test_authored_oracles(self):
        cases = [([0, 10, 0, -10, 0], {(20, 0): 1}),
                 ([0, 10, 4, 8, 0], {(4, 6): 1, (10, 5): 1}),
                 ([0, 0, 4, 4, 1, 1, 3, 3, 0, 0], {(2, 2): 1, (4, 2): 1}),
                 ([0, 4, 1, 5, 2, 6, 0], {(3, 2.5): 1, (3, 3.5): 1, (6, 3): 1}),
                 ([10, 14, 10, 14, 10], {(4, 12): 2}), ([7, 7, 7], {})]
        for values, expected in cases:
            self.assertEqual(histogram(values), Counter(expected))

    def test_phase_reversal_offset_sign_and_repetition_invariants(self):
        for values in ([0, 10, 0, -10, 0], [0, 10, 4, 8, 0], [0, 4, 1, 5, 2, 6, 0], [0, 0, 4, 1, 3, 0, 0]):
            expected = histogram(values)
            ring = values[:-1]
            for i in range(len(ring)):
                rotated = ring[i:]+ring[:i]
                self.assertEqual(histogram(rotated+[rotated[0]]), expected)
            self.assertEqual(histogram(values[::-1]), expected)
            self.assertEqual(histogram([x+7 for x in values]), Counter({(r, m+7): c for (r, m), c in expected.items()}))
            self.assertEqual(histogram([-x for x in values]), Counter({(r, -m): c for (r, m), c in expected.items()}))
            self.assertEqual(histogram(ring*3+[ring[0]]), Counter({key: count*3 for key, count in expected.items()}))

    def test_independent_cyclic_minimum_pair_reference(self):
        # A circular adjacent minimum range is enclosed by both neighbors.
        # Remove it directly, independently of the production anchored stack.
        from itertools import product

        def reference(raw):
            ring = []
            for value in raw[:-1]:
                if not ring or value != ring[-1]:
                    ring.append(value)
            while len(ring) > 1 and ring[-1] == ring[0]:
                ring.pop()
            ring = [v for i, v in enumerate(ring) if len(ring) > 1 and
                    ((v > ring[i-1] and v > ring[(i+1) % len(ring)]) or
                     (v < ring[i-1] and v < ring[(i+1) % len(ring)]))]
            counted = Counter()
            while ring:
                i = min(range(len(ring)), key=lambda j: abs(ring[j]-ring[(j+1) % len(ring)]))
                a, b = ring[i], ring[(i+1) % len(ring)]
                counted[(abs(a-b), (a+b)/2)] += 1
                ring = [v for j, v in enumerate(ring) if j not in (i, (i+1) % len(ring))]
            return counted

        for length in range(1, 7):
            for ring in product((-1, 0, 1), repeat=length):
                values = list(ring)+[ring[0]]
                self.assertEqual(histogram(values), reference(values))

    def test_total_variation_and_equal_peak_exposure(self):
        simple, nested = model.rainflow_closed([0, 10, 0]), model.rainflow_closed([0, 10, 2.5, 7.5, 0])
        self.assertEqual((simple["full_cycle_count"], nested["full_cycle_count"]), (1, 2))
        for result in (simple, nested):
            self.assertEqual(result["total_variation_Pa"], result["twice_counted_range_sum_Pa"])
            self.assertEqual(result["half_cycle_count"], 0)

    def test_closed_numeric_domain_refusals(self):
        for values in ([0, 1], [0, float("inf"), 0], [0, True, 0], [0, 10**1000, 0],
                       [0., 5e-324, 0.], [-5e-324, 1e-323, -5e-324]):
            with self.assertRaises(ValueError):
                model.rainflow_closed(values)


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.history = json.loads((HERE/"authored-unit-history.json").read_bytes())
        self.pin = json.loads((HERE/"authored-unit-pin.json").read_bytes())

    def consume(self, history=None, pin=None):
        history = self.history if history is None else history
        pin = deepcopy(self.pin) if pin is None else deepcopy(pin)
        raw = (json.dumps(history, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()
        pin["payload_sha256"], pin["payload_bytes"] = hashlib.sha256(raw).hexdigest(), len(raw)
        with tempfile.TemporaryDirectory(prefix="closed-cycles-unit-") as directory:
            path = Path(directory)/"history.json"
            path.write_bytes(raw)
            return model.consume_file(path, pin)

    def test_pinned_exchange_independent_equilibrium_and_affine_cycles(self):
        result = model.consume_file(HERE/"authored-unit-history.json", self.pin)
        self.assertEqual(result["cycle_exposure"]["full_cycle_count"], 1)
        reference = self.history["material_reference"]
        rho, omega, radius, tip = reference["density_kg_m3"], 1500*2*math.pi/60, .275, .5
        axial = rho*omega**2*(tip**2-radius**2)/2
        coefficient = (50/.45)*(tip-radius)**2/2*.006/(2*(.04*.006**3/12))
        cycle = result["cycle_exposure"]["cycles"][0]
        self.assertTrue(math.isclose(cycle["range_Pa"], coefficient, rel_tol=1e-12))
        self.assertTrue(math.isclose(cycle["mean_stress_Pa"], axial-coefficient/2, rel_tol=1e-12))
        self.assertLess(min(r["normal_stress_Pa"] for r in self.history["samples"]), 0)
        for key in ("qualified_fatigue_curve", "physical_Miner_damage", "remaining_life"):
            self.assertIsNone(result[key])
        self.assertFalse(result["physical_validation"])

    def test_raw_data_and_caller_pin_refusal(self):
        pin = deepcopy(self.pin)
        pin["payload_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "raw payload"):
            model.consume_file(HERE/"authored-unit-history.json", pin)
        pin = deepcopy(self.pin)
        pin["source_sha256"][model.PRODUCER_SOURCE] = "0"*64
        with self.assertRaisesRegex(ValueError, "source binding"):
            self.consume(pin=pin)

    def test_source_units_even_with_coherent_repin(self):
        self.history["base_beam"]["units"]["force"] = "lbf"
        # A fresh raw pin cannot turn unsupported source units into SI evidence.
        with self.assertRaisesRegex(ValueError, "source units"):
            self.consume()

    def test_identity_point_configuration_and_channel_refusals(self):
        for mutate in (lambda h: h.update(component_id="other-blade"),
                       lambda h: h["material_point"].update(surface_normalized_y=1),
                       lambda h: h["base_beam"].update(rpm=1501.),
                       lambda h: h.update(stress_channel="maximum_nominal_von_mises_Pa"),
                       lambda h: h["samples"][1].update(normal_stress_Pa=abs(h["samples"][1]["normal_stress_Pa"]))):
            history = deepcopy(self.history)
            mutate(history)
            with self.assertRaises(ValueError):
                self.consume(history)

    def test_missing_unsupported_or_open_knots_refuse_whole_block(self):
        for mutate in (lambda h: h["samples"].pop(1),
                       lambda h: h["samples"][1].update(source_domain_reasons=["small_slope"]),
                       lambda h: h.update(eligible_for_cycle_counting=False),
                       lambda h: h["samples"][-1].update(flap_load_scale=.1),
                       lambda h: h["samples"][1].update(time_s=0)):
            history = deepcopy(self.history)
            mutate(history)
            with self.assertRaises(ValueError):
                self.consume(history)

    def test_independent_equilibrium_catches_coherent_wrong_signed_components(self):
        row = self.history["samples"][1]
        row["bending_moment_N_m"] *= 1.1
        row["surface_bending_stress_Pa"] *= 1.1
        row["normal_stress_Pa"] = row["centrifugal_normal_stress_Pa"]-row["surface_bending_stress_Pa"]
        with self.assertRaisesRegex(ValueError, "equilibrium"):
            self.consume()

    def test_partial_strength_cannot_be_promoted(self):
        for mutate in (lambda h: h.update(remaining_life=100.),
                       lambda h: h["material_reference"].update(qualified_fatigue_curve={"invented": True}),
                       lambda h: h.update(physical_validation=True),
                       lambda h: h["assumptions"].update(dynamics_validation="validated")):
            history = deepcopy(self.history)
            mutate(history)
            with self.assertRaises(ValueError):
                self.consume(history)

    def test_material_resolution_contradictions_even_after_raw_repin(self):
        for key in ("density_kg_m3", "youngs_modulus_Pa"):
            history = deepcopy(self.history)
            history["resolved_materials"][0][key] *= 2
            with self.assertRaisesRegex(ValueError, "material-reference"):
                self.consume(history)
        history = deepcopy(self.history)
        history["base_beam"]["material_temperature_K"] = 290.
        history["fixed_configuration"]["material_temperature_K"] = 290.
        history["configuration_sha256"] = model.digest(history["fixed_configuration"])
        pin = deepcopy(self.pin)
        pin["configuration_sha256"] = history["configuration_sha256"]
        with self.assertRaisesRegex(ValueError, "only288.15K"):
            self.consume(history, pin)

    def test_authored_material_direct_resolution_and_contradiction(self):
        declaration = {"material_id": "authored-material", "kind": "authored_isotropic_sensitivity",
                       "density_kg_m3": 2700., "youngs_modulus_Pa": 70e9,
                       "temperature_min_K": 280., "temperature_max_K": 300.,
                       "provenance": "Authored sensitivity, not a material qualification."}
        resolved = {"material_id": declaration["material_id"], "density_kg_m3": declaration["density_kg_m3"],
                    "youngs_modulus_Pa": declaration["youngs_modulus_Pa"], "evidence_class": "authored_sensitivity",
                    "reference": deepcopy(declaration), "qualified_allowable_stress_Pa": None,
                    "strength_assessment": "not_available"}
        model._material_resolution(declaration, resolved, 288.15)
        for key in ("density_kg_m3", "youngs_modulus_Pa", "evidence_class", "reference"):
            changed = deepcopy(resolved)
            changed[key] = 5400. if key == "density_kg_m3" else 140e9 if key == "youngs_modulus_Pa" else "wrong"
            with self.assertRaisesRegex(ValueError, "contradiction"):
                model._material_resolution(declaration, changed, 288.15)
        with self.assertRaisesRegex(ValueError, "temperature"):
            model._material_resolution(declaration, resolved, 301.)

    def test_public_authored_material_coherent_density_forgery(self):
        history = json.loads((HERE/"authored-material-unit-history.json").read_bytes())
        pin = json.loads((HERE/"authored-material-unit-pin.json").read_bytes())
        self.assertEqual(self.consume(history, pin)["status"], "closed_block_exposure_counted")
        original_configuration = history["configuration_sha256"]
        original_point = history["material_point_sha256"]
        history["resolved_materials"][0]["density_kg_m3"] *= 2
        for row in history["samples"]:
            row["axial_force_N"] *= 2
            row["centrifugal_normal_stress_Pa"] *= 2
            row["normal_stress_Pa"] = row["centrifugal_normal_stress_Pa"]+history["material_point"]["surface_normalized_y"]*row["surface_bending_stress_Pa"]
        history["material_reference"]["density_kg_m3"] *= 2
        history["material_reference"]["resolved_reference_sha256"] = model.digest(history["resolved_materials"][0])
        self.assertEqual(history["configuration_sha256"], original_configuration)
        self.assertEqual(history["material_point_sha256"], original_point)
        with self.assertRaisesRegex(ValueError, "authored declaration/resolved material contradiction"):
            self.consume(history, pin)

    def test_duplicate_json_fields_refused_after_raw_repin(self):
        raw = b'{"schema_version":1,"schema_version":2}'
        pin = deepcopy(self.pin)
        pin["payload_sha256"], pin["payload_bytes"] = hashlib.sha256(raw).hexdigest(), len(raw)
        with tempfile.TemporaryDirectory(prefix="closed-cycles-unit-") as directory:
            path = Path(directory)/"duplicate.json"
            path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                model.consume_file(path, pin)


if __name__ == "__main__":
    unittest.main()
