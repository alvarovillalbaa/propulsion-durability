"""Frozen exploratory criterion-coordinate and one-row influence audit."""

import argparse
from decimal import Decimal as D, localcontext
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = ("pooled_log_stress", "shared_slope_axial", "shared_slope_circumferential",
         "separate_slope_axial", "separate_slope_circumferential", "pooled_log_cycles_inverted")
ZERO = D(0)
TOL = D("1e-45")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("nonfinite JSON token: " + value)
    return json.loads(path.read_bytes(), object_pairs_hook=pairs, parse_constant=invalid)


def positive(token):
    require(isinstance(token, str) and 0 < len(token) <= 128, "decimal string required")
    value = D(token)
    require(value.is_finite() and value > 0 and abs(value.adjusted()) < 1000,
            "positive finite coordinate required")
    return value


def moments(points):
    require(len(points) >= 2, "at least two rows required")
    mx = sum((p["x"] for p in points), ZERO) / len(points)
    my = sum((p["y"] for p in points), ZERO) / len(points)
    xx = sum(((p["x"] - mx) ** 2 for p in points), ZERO)
    xy = sum(((p["x"] - mx) * (p["y"] - my) for p in points), ZERO)
    yy = sum(((p["y"] - my) ** 2 for p in points), ZERO)
    require(xx > 0 and yy > 0, "degenerate coordinate spread")
    return mx, my, xx, xy, yy


def curves(points):
    mx, my, xx, xy, yy = moments(points)
    groups = [[p for p in points if p["orientation"] == name]
              for name in ("axial", "circumferential")]
    group_moments = [moments(group) for group in groups]
    shared_b = sum((m[3] for m in group_moments), ZERO) / sum((m[2] for m in group_moments), ZERO)
    pooled_b = xy / xx
    require(xy != 0, "zero covariance cannot define inverse crossing")
    reverse_b = yy / xy
    values = [(my - pooled_b * mx, pooled_b)]
    values.extend((m[1] - shared_b * m[0], shared_b) for m in group_moments)
    values.extend((m[1] - m[3] / m[2] * m[0], m[3] / m[2]) for m in group_moments)
    values.append((my - reverse_b * mx, reverse_b))
    for _, b in values:
        require(b < 0, "nonnegative stress slope cannot define a decreasing crossing")
    return dict(zip(NAMES, values))


def evaluate(a, b, points, target_n, target_s):
    require(b < 0 and target_n > 0 and target_s > 0, "decreasing curve and positive targets required")
    x = (target_n / D(100000)).ln()
    predicted_s = (a + b * x).exp()
    crossing_n = D(100000) * ((target_s.ln() - a) / b).exp()
    return {"a": str(a), "b": str(b), "reported_stress_at_target_cycles_ksi": str(predicted_s),
            "central_crossing_cycles_at_target_stress": str(crossing_n),
            "stress_margin_ksi": str(predicted_s - target_s),
            "crossing_margin_cycles": str(crossing_n - target_n),
            "coordinate_comparison": "at_or_above" if predicted_s >= target_s else "below",
            "target_cycles_within_retained_group_range": min(p["cycles"] for p in points) <= target_n <= max(p["cycles"] for p in points),
            "target_stress_within_retained_group_range": min(p["stress"] for p in points) <= target_s <= max(p["stress"] for p in points),
            "crossing_within_retained_group_cycle_range": min(p["cycles"] for p in points) <= crossing_n <= max(p["cycles"] for p in points)}


def analyze(rows, target_n=D(240000), target_s=D(34)):
    with localcontext() as ctx:
        ctx.prec = 60
        ids, points = set(), []
        for row in rows:
            locator = row["row_locator"]
            require(isinstance(locator, str) and locator and locator not in ids, "unique locator required")
            ids.add(locator)
            require(row["orientation"] in ("axial", "circumferential") and row["starred"] is False and
                    row["mechanical_outcome"] == "not_independently_resolved", "unsupported row semantics")
            n, s = positive(row["published_cycles_token"]), positive(row["reported_stress_ksi_token"])
            points.append(dict(locator=locator, orientation=row["orientation"], cycles=n, stress=s,
                               x=(n / D(100000)).ln(), y=s.ln()))
        points.sort(key=lambda p: p["locator"])
        output = []
        for omitted in [None] + [p["locator"] for p in points]:
            retained = [p for p in points if p["locator"] != omitted]
            values = {}
            for name, (a, b) in curves(retained).items():
                group_name = "circumferential" if name.endswith("circumferential") else "axial" if name.endswith("axial") else None
                group = [p for p in retained if group_name is None or p["orientation"] == group_name]
                values[name] = evaluate(a, b, group, target_n, target_s)
            output.append({"omitted_row_locator": omitted, "retained_count": len(retained), "curves": values})
        return output


def parent_differences(full, parent):
    c = parent["analysis"]["models"]
    expected = {}
    for name, key, indicator in (("pooled_log_stress", "pooled", 0),
                                 ("shared_slope_axial", "common_slope_orientation_offset", 0),
                                 ("shared_slope_circumferential", "common_slope_orientation_offset", 1),
                                 ("separate_slope_axial", "separate_slopes", 0),
                                 ("separate_slope_circumferential", "separate_slopes", 1)):
        p = c[key]["coefficients"]
        expected[name] = (D(p["a"]) + indicator * D(p["g"]), D(p["b"]) + indicator * D(p["d"]))
    r = parent["analysis"]["direction_sensitivity"]["x_response"]
    expected["pooled_log_cycles_inverted"] = (-D(r["intercept"]) / D(r["slope"]), D(1) / D(r["slope"]))
    return [abs(D(full[name][key]) - value) for name, values in expected.items() for key, value in zip(("a", "b"), values)]


def generate(expected_freeze):
    require(sha(HERE / "freeze.json") == expected_freeze, "freeze raw hash mismatch")
    freeze = read(HERE / "freeze.json")
    for name, expected in freeze["owner_files"].items():
        p = ROOT / name
        require(not Path(name).is_absolute() and p.resolve().is_relative_to(ROOT) and sha(p) == expected,
                "frozen owner input changed: " + name)
    protocol = read(HERE / "protocol.json")
    require(protocol["study_id"] == "AE05-coupon-criterion-audit-v1" and protocol["models"] == list(NAMES) and
            protocol["target_cycles"] == "240000" and protocol["target_reported_stress_ksi"] == "34" and
            protocol["numeric_precision"] == 60 and protocol["reference_cycles"] == "100000", "registered protocol differs")
    data = read(ROOT / protocol["source_data"])
    require(data["reported_count"] == 18 and data["listed_count"] == 20 and data["unknown_unreported_count"] == 2 and
            len(data["rows"]) == 18 and sum(r["orientation"] == "axial" for r in data["rows"]) == 10,
            "source campaign denominator differs")
    with localcontext() as ctx:
        ctx.prec = 60
        cases = analyze(data["rows"], positive(protocol["target_cycles"]), positive(protocol["target_reported_stress_ksi"]))
        diffs = parent_differences(cases[0]["curves"], read(ROOT / protocol["source_result"]))
        require(max(diffs) <= TOL, "parent full-table coefficient disagreement")
        summary = {}
        for name in NAMES:
            rows = [c["curves"][name] for c in cases[1:]]
            summary[name] = {"full_table_comparison": cases[0]["curves"][name]["coordinate_comparison"],
                             "loo_at_or_above_count": sum(r["coordinate_comparison"] == "at_or_above" for r in rows),
                             "loo_count": len(rows),
                             "loo_min_stress_ksi": str(min(D(r["reported_stress_at_target_cycles_ksi"]) for r in rows)),
                             "loo_max_stress_ksi": str(max(D(r["reported_stress_at_target_cycles_ksi"]) for r in rows))}
    return {"schema_version": "coupon-criterion-audit/1.0.0", "study_id": protocol["study_id"],
            "freeze_sha256": expected_freeze, "status": "complete", "cases": cases, "summary": summary,
            "parent_maximum_coefficient_difference": str(max(diffs)), "evaluations": len(cases) * len(NAMES),
            "source_rows": 18, "listed_coupons": 20, "unknown_unreported_coupons": 2,
            "new_measurements": 0, "published_NASA_curve_reproduced": False,
            "qualified_fatigue_curve": None, "physical_Miner_damage": None, "remaining_life": None,
            "physical_validation": False, "interpretation": "Reported-coordinate influence audit only; LOO is not uncertainty or a physical pass."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--capture", action="store_true")
    group.add_argument("--check", action="store_true")
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    result = generate(args.freeze_sha256)
    target = HERE / "results" / "study.json"
    if args.capture:
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as stream:
            stream.write(encoded(result))
    else:
        require(target.read_bytes() == encoded(result), "exact-byte replay differs")
    print(json.dumps({"status": result["status"], "evaluations": result["evaluations"], "sha256": sha(target)}))


if __name__ == "__main__":
    main()
