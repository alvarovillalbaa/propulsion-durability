"""Authored crossings, invariance and explicit refusal controls."""

from decimal import Decimal as D, localcontext
import importlib.util
from pathlib import Path
import tempfile
import unittest


PATH = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("criterion", PATH / "audit.py")
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)
spec2 = importlib.util.spec_from_file_location("independent", PATH / "independent_check.py")
independent = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(independent)


def points():
    # Exact authored log lines y=4-x/10 (axial), y=3-x/10 (circumferential).
    return [dict(x=D(x), y=D(base)-D(x)/10, orientation=name)
            for name, base in (("axial", 4), ("circumferential", 3)) for x in (-1, 0, 1)]


def rows():
    return [dict(row_locator=f"{name}-{n}", orientation=name, starred=False,
                 mechanical_outcome="not_independently_resolved",
                 published_cycles_token=str(n), reported_stress_ksi_token=str(s))
            for name, scale in (("axial", 1), ("circumferential", 2))
            for n,s in ((10000,80*scale),(100000,40*scale),(1000000,20*scale))]


class AuditControls(unittest.TestCase):
    def test_loo_keeps_every_authored_row_once_and_permutation(self):
        source = rows()
        result = model.analyze(source)
        self.assertEqual(len(result), 7)
        self.assertEqual(result[0]["retained_count"], 6)
        self.assertEqual({r["omitted_row_locator"] for r in result[1:]}, {r["row_locator"] for r in source})
        self.assertTrue(all(r["retained_count"] == 5 and len(r["curves"]) == 6 for r in result[1:]))
        self.assertEqual(result, model.analyze(list(reversed(source))))

    def test_duplicate_starred_unknown_outcomes_refused(self):
        for key, value in (("row_locator", rows()[1]["row_locator"]), ("starred", True),
                           ("mechanical_outcome", "failed"), ("orientation", "unknown")):
            data = rows()
            data[0][key] = value
            with self.assertRaises(ValueError):
                model.analyze(data)

    def test_separate_and_shared_authored_lines(self):
        with localcontext() as c:
            c.prec = 60
            result = model.curves(points())
            self.assertEqual(result["shared_slope_axial"], (D(4), D("-0.1")))
            self.assertEqual(result["shared_slope_circumferential"], (D(3), D("-0.1")))
            self.assertEqual(result["separate_slope_axial"], (D(4), D("-0.1")))
            self.assertEqual(result["pooled_log_stress"], (D("3.5"), D("-0.1")))

    def test_exact_crossing_equality(self):
        p = [dict(cycles=D(n), stress=D(s)) for n,s in ((1,1),(1000000,100))]
        result = model.evaluate(D(0), D(-1), p, D(100000), D(1))
        self.assertEqual(D(result["central_crossing_cycles_at_target_stress"]), D(100000))
        self.assertEqual(result["coordinate_comparison"], "at_or_above")
        self.assertEqual(D(result["stress_margin_ksi"]), 0)

    def test_threshold_below_and_above(self):
        p = [dict(cycles=D(n), stress=D(s)) for n,s in ((1,1),(1000000,100))]
        self.assertEqual(model.evaluate(D(0),D(-1),p,D(200000),D(1))["coordinate_comparison"], "below")
        self.assertEqual(model.evaluate(D(0),D(-1),p,D(50000),D(1))["coordinate_comparison"], "at_or_above")

    def test_refuse_nonpositive_targets_and_slope(self):
        p = [dict(cycles=D(1), stress=D(1))]
        for b,n,s in ((0,1,1),(1,1,1),(-1,0,1),(-1,1,0)):
            with self.assertRaises(ValueError):
                model.evaluate(D(0),D(b),p,D(n),D(s))

    def test_refuse_constant_or_increasing_coordinates(self):
        with self.assertRaises(ValueError):
            model.moments([dict(x=D(1),y=D(1))]*2)
        bad = points()
        for p in bad:
            p["y"] = -p["y"]
        with self.assertRaises(ValueError):
            model.curves(bad)

    def test_missing_group_refused(self):
        with self.assertRaises(ValueError):
            model.curves(points()[:3])

    def test_common_log_rescaling_preserves_slopes(self):
        original = model.curves(points())
        changed = model.curves([dict(p, y=p["y"]+2) for p in points()])
        for name in model.NAMES:
            self.assertEqual(original[name][1], changed[name][1])
            self.assertEqual(original[name][0]+2, changed[name][0])

    def test_independent_normal_equation_fixture(self):
        a,b,*_ = independent.normal([(D(-1),D(5)),(D(0),D(4)),(D(1),D(3))])
        self.assertEqual((a,b), (D(4),D(-1)))
        with self.assertRaises(ValueError):
            independent.normal([(D(1),D(1))]*3)

    def test_nonfinite_nonpositive_tokens_refused(self):
        for token in ("NaN", "Infinity", "0", "-1", 1):
            with self.assertRaises(ValueError):
                model.positive(token)

    def test_duplicate_and_nonfinite_json_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"input.json"
            for value in ('{"x":1,"x":2}', '{"x":NaN}'):
                path.write_text(value)
                with self.assertRaises(ValueError):
                    model.read(path)


if __name__ == "__main__":
    unittest.main()
