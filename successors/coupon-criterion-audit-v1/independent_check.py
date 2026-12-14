"""Decimal80 uncentered equations; no imports from the primary analysis."""

import argparse
from decimal import Decimal as D, localcontext
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def normal(rows):
    n = D(len(rows))
    sx, sy = sum((x for x, y in rows), D(0)), sum((y for x, y in rows), D(0))
    sxx = sum((x*x for x, y in rows), D(0))
    syy = sum((y*y for x, y in rows), D(0))
    sxy = sum((x*y for x, y in rows), D(0))
    determinant = n*sxx - sx*sx
    if determinant <= 0:
        raise ValueError("singular independent normal equations")
    a, b = (sxx*sy - sx*sxy)/determinant, (n*sxy - sx*sy)/determinant
    return a, b, (sxx-sx*sx/n), (sxy-sx*sy/n), (syy-sy*sy/n), sx/n, sy/n


def check():
    data = json.loads((ROOT / "successors/reported-coupon-fatigue-v1/data.json").read_bytes())
    study = json.loads((HERE / "results/study.json").read_bytes())
    with localcontext() as ctx:
        ctx.prec = 80
        points = [(r["row_locator"], r["orientation"],
                   (D(r["published_cycles_token"])/100000).ln(), D(r["reported_stress_ksi_token"]).ln()) for r in data["rows"]]
        points.sort()
        maximum, count = D(0), 0
        for case in study["cases"]:
            rows = [p for p in points if p[0] != case["omitted_row_locator"]]
            pooled = normal([(p[2], p[3]) for p in rows])
            groups = [normal([(p[2], p[3]) for p in rows if p[1] == name]) for name in ("axial", "circumferential")]
            shared = (groups[0][3]+groups[1][3])/(groups[0][2]+groups[1][2])
            reverse = normal([(p[3], p[2]) for p in rows])
            expected = {"pooled_log_stress": pooled[:2],
                        "shared_slope_axial": (groups[0][6]-shared*groups[0][5], shared),
                        "shared_slope_circumferential": (groups[1][6]-shared*groups[1][5], shared),
                        "separate_slope_axial": groups[0][:2], "separate_slope_circumferential": groups[1][:2],
                        "pooled_log_cycles_inverted": (-reverse[0]/reverse[1], D(1)/reverse[1])}
            if case["retained_count"] != len(rows):
                raise ValueError("independent retained denominator mismatch")
            for name, (a, b) in expected.items():
                actual = case["curves"][name]
                stress = (a+b*(D(240000)/100000).ln()).exp()
                crossing = D(100000)*((D(34).ln()-a)/b).exp()
                values = {"a": a, "b": b, "reported_stress_at_target_cycles_ksi": stress,
                          "central_crossing_cycles_at_target_stress": crossing,
                          "stress_margin_ksi": stress-34, "crossing_margin_cycles": crossing-240000}
                for key, value in values.items():
                    maximum = max(maximum, abs(D(actual[key])-value)); count += 1
                # Use logarithms for the independent threshold decision.
                comparison = "at_or_above" if a+b*(D(240000)/100000).ln() >= D(34).ln() else "below"
                if actual["coordinate_comparison"] != comparison:
                    raise ValueError("independent threshold mismatch")
                orientation = "circumferential" if name.endswith("circumferential") else "axial" if name.endswith("axial") else None
                group = [p for p in rows if orientation is None or p[1] == orientation]
                for key, value in (
                    ("target_cycles_within_retained_group_range", min(p[2] for p in group) <= (D(240000)/100000).ln() <= max(p[2] for p in group)),
                    ("target_stress_within_retained_group_range", min(p[3] for p in group) <= D(34).ln() <= max(p[3] for p in group)),
                    ("crossing_within_retained_group_cycle_range", min(p[2] for p in group) <= ((D(34).ln()-a)/b) <= max(p[2] for p in group))):
                    if actual[key] is not value:
                        raise ValueError("independent support mismatch: " + key)
        if len(study["cases"]) != 19 or count != 684 or maximum > D("1e-45"):
            raise ValueError("independent count or numerical discrepancy")
    return {"status": "PASS", "precision": 80, "numeric_comparisons": count,
            "threshold_comparisons": 114, "support_comparisons": 342,
            "maximum_absolute_difference": str(maximum), "absolute_tolerance": "1e-45",
            "analysis_code_imported": False, "physical_validation": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    value = (json.dumps(check(), sort_keys=True, indent=2) + "\n").encode()
    path = HERE / "results/independent.json"
    if args.check:
        if path.read_bytes() != value:
            raise ValueError("independent exact-byte replay differs")
    else:
        with path.open("xb") as stream:
            stream.write(value)
    print(value.decode(), end="")


if __name__ == "__main__":
    main()
