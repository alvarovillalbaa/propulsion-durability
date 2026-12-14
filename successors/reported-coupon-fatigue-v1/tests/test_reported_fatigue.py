"""T2 authored coordinates only; never loads the published study rows."""

from decimal import Decimal, Inexact, ROUND_UP, localcontext
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import reported_fatigue as model
import study


D = Decimal


def authored(log_rows):
    with localcontext() as context:
        context.prec = 90
        rows = [{"row_locator": "authored-" + str(index), "orientation": orientation,
                 "reported_stress_ksi_token": str(D(y).exp()),
                 "published_cycles_token": str(D(100000) * D(x).exp()),
                 "starred": False, "mechanical_outcome": "not_independently_resolved"}
                for index, (orientation, x, y) in enumerate(log_rows)]
    return {"study_id": "authored-only", "listed_count": len(rows) + 2,
            "reported_count": len(rows), "unknown_unreported_count": 2, "rows": rows}


def interaction_fixture():
    return authored([(o, x, str(D(3) - D("0.5") * D(x) +
                      (D("0.2") + D("0.1") * D(x) if o == "circumferential" else D(0))))
                     for o in model.ORIENTATIONS for x in ("-1", "0", "1")])


class ReportedCoordinateTests(unittest.TestCase):
    def close(self, actual, expected, tolerance="1e-50"):
        with localcontext(model.CONTEXT):
            self.assertLessEqual(abs(D(actual) - D(expected)), D(tolerance))

    def test_known_interaction_ground_truth_and_every_row(self):
        result = model.analyze(interaction_fixture())
        self.assertTrue(result["numeric_checks_passed"])
        fit = result["models"]["separate_slopes"]
        for key, expected in {"a": "3", "b": "-.5", "g": ".2", "d": ".1"}.items():
            self.close(fit["coefficients"][key], expected)
        self.close(fit["sse"], "0")
        self.assertEqual(fit["n"], 6)
        self.assertEqual(len(fit["rows"]), 6)
        self.assertEqual(result["mechanical_outcome"], "not_independently_resolved")
        self.assertIsNone(result["qualified_fatigue_curve"])
        self.assertIsNone(result["physical_Miner_damage"])
        self.assertIsNone(result["remaining_life"])

    def test_common_slope_offset_and_ratio_ground_truth(self):
        data = authored([(o, x, str(D(2) - D(".3") * D(x) +
                         (D(".4") if o == "circumferential" else 0)))
                         for o in model.ORIENTATIONS for x in ("-1", "0", "1")])
        result = model.analyze(data)
        fit = result["models"]["common_slope_orientation_offset"]
        for key, expected in {"a": "2", "b": "-.3", "g": ".4", "d": "0"}.items():
            self.close(fit["coefficients"][key], expected)
        with localcontext(model.CONTEXT):
            expected = D(".4").exp()
        points = result["orientation_ratios"]["common_slope_orientation_offset"]["points"]
        self.assertEqual([p["location"] for p in points], ["overlap_min", "overlap_max", "reference"])
        for point in points:
            self.close(point["circumferential_over_axial_reported_stress_ratio"], expected)

    def test_direction_is_not_inverse_and_slope_product_is_r_squared(self):
        data = authored([(o, x, y) for o in model.ORIENTATIONS
                         for x, y in (("0", "0"), ("1", "-1"), ("2", "-1"))])
        result = model.analyze(data)
        self.close(result["models"]["pooled"]["coefficients"]["b"], "-.5")
        reverse = result["direction_sensitivity"]
        self.close(reverse["x_response"]["slope"], "-1.5")
        self.close(reverse["inverse_stress_fit"]["slope"], "-2")
        self.close(reverse["slope_product"], ".75")
        self.close(reverse["pooled_r_squared"], ".75")
        self.close(reverse["product_minus_r_squared"], "0")
        self.close(reverse["x_response"]["intercept"], "0")
        with localcontext(model.CONTEXT):
            expected_inverse_intercept = -D(1) / D(3)
        self.close(reverse["inverse_stress_fit"]["intercept"], expected_inverse_intercept)

    def test_rmse_is_sse_over_n_and_hierarchy_orthogonality(self):
        result = model.analyze(interaction_fixture())
        self.assertTrue(result["diagnostics"]["passed"])
        self.assertTrue(result["diagnostics"]["nested_sse_nonincreasing"])
        self.close(result["diagnostics"]["separate_minus_sum_group_sse"], "0")
        for fit in result["models"].values():
            with localcontext(model.CONTEXT):
                expected = (D(fit["sse"]) / D(fit["n"])).sqrt()
            self.close(fit["rmse"], expected)

    def test_common_rescalings_preserve_declared_invariants(self):
        result = model.analyze(interaction_fixture())
        self.assertEqual([p["factor_token"] for p in result["rescaling_checks"]], ["0.45", "0.55", "1/0.55"])
        self.assertTrue(all(p["passed"] for p in result["rescaling_checks"]))

    def test_permutation_keeps_all_rows_and_same_results(self):
        data = interaction_fixture()
        baseline = model.analyze(data)
        data["rows"].reverse()
        self.assertEqual(model.analyze(data), baseline)

    def test_hostile_decimal_context_cannot_change_output(self):
        data = interaction_fixture()
        expected = model.analyze(data)
        with localcontext() as context:
            context.prec = 3
            context.rounding = ROUND_UP
            context.Emax = 2
            context.Emin = -2
            context.traps[Inexact] = True
            self.assertEqual(model.analyze(data), expected)

    def test_overlap_only_no_extrapolated_reference(self):
        data = authored([(o, x, y) for o, pairs in (
            ("axial", (("-3", "3"), ("-2", "2"))),
            ("circumferential", (("1", "1"), ("2", "0")))) for x, y in pairs])
        for ratio in model.analyze(data)["orientation_ratios"].values():
            self.assertEqual(ratio, {"status": "no_overlap", "points": []})

    def test_constant_stress_has_explicit_undefined_reverse(self):
        data = authored([(o, x, "2") for o in model.ORIENTATIONS for x in ("-1", "0", "1")])
        result = model.analyze(data)
        self.assertIsNone(result["models"]["pooled"]["r_squared"])
        self.assertEqual(result["direction_sensitivity"]["x_response"]["status"], "undefined_constant_stress")
        self.assertIsNone(result["direction_sensitivity"]["inverse_stress_fit"]["slope"])

    def test_duplicate_locators_and_bad_denominators_refuse(self):
        data = interaction_fixture()
        data["rows"][1]["row_locator"] = data["rows"][0]["row_locator"]
        with self.assertRaisesRegex(ValueError, "unique"):
            model.analyze(data)
        data = interaction_fixture()
        data["unknown_unreported_count"] = 0
        with self.assertRaisesRegex(ValueError, "denominator"):
            model.analyze(data)

    def test_nonpositive_nonfinite_nonstring_and_oversized_tokens_refuse(self):
        for token in ("0", "-1", "NaN", "Infinity", "1e1001", 3.0, "1" * 129):
            with self.subTest(token=token):
                data = interaction_fixture()
                data["rows"][0]["reported_stress_ksi_token"] = token
                with self.assertRaises(ValueError):
                    model.analyze(data)

    def test_starred_unknown_labels_and_singular_orientation_refuse(self):
        for key, value in (("starred", True), ("starred", None), ("mechanical_outcome", "failure")):
            data = interaction_fixture()
            data["rows"][0][key] = value
            with self.assertRaises(ValueError):
                model.analyze(data)
        data = interaction_fixture()
        for row in data["rows"]:
            if row["orientation"] == "axial":
                row["published_cycles_token"] = "100000"
        with self.assertRaisesRegex(ValueError, "distinct"):
            model.analyze(data)


class DriverTests(unittest.TestCase):
    def test_strict_json_rejects_duplicate_and_nonfinite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "authored.json"
            for value in ('{"a":1,"a":2}', '{"a":NaN}'):
                path.write_text(value)
                with self.assertRaises(ValueError):
                    study.read(path)

    def test_missing_or_changed_freeze_refuses_before_result_write(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(study, "HERE", Path(directory)):
            with self.assertRaises(ValueError):
                study.generate("invalid")
            self.assertFalse((Path(directory) / "results").exists())

    def test_exclusive_capture_exact_replay_and_failure_exit(self):
        # Manufactured result only; no registered study data, freeze or fit.
        with tempfile.TemporaryDirectory() as directory, patch.object(study, "HERE", Path(directory)):
            result = {"status": "analysis_error", "reason": "authored failure"}
            with patch.object(study, "generate", return_value=result):
                self.assertEqual(study.main(["--capture", "--freeze-sha256", "a" * 64]), 1)
                self.assertEqual(study.main(["--check", "--freeze-sha256", "a" * 64]), 1)
                with self.assertRaises(FileExistsError):
                    study.main(["--capture", "--freeze-sha256", "a" * 64])
            captured = Path(directory) / "results" / "study.json"
            self.assertEqual(json.loads(captured.read_bytes()), result)
            with patch.object(study, "generate", return_value={"status": "complete"}):
                with self.assertRaisesRegex(ValueError, "replay"):
                    study.main(["--check", "--freeze-sha256", "a" * 64])


if __name__ == "__main__":
    unittest.main()
