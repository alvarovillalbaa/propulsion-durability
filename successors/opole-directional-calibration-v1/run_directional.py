"""Calibrate separate life interval endpoints on fixed Opole programme splits."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-programme-calibration-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/opole-programme-calibration-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
ARMS = ("matched", "endpoint_inclusive")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def claim(path, value):
    with path.open("xb") as file:
        file.write(encode(value))


def bind():
    plan = read(HERE / "protocol.json")
    receipt_pin = plan["symmetric_receipt_sha256"]
    need(digest(RECEIPT) == receipt_pin, "pinned symmetric calibration verification")
    proof = read(RECEIPT)
    study = PARENT / "results/study.json"
    source_freeze = PARENT / "freeze.json"
    need(proof["byte_identical_replay"] and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["study_sha256"] == digest(study) and proof["freeze_sha256"] == digest(source_freeze),
         "verified symmetric calibration archive")
    source = read(study)
    need(source["study"] == plan["parent_study"] and source["freeze_sha256"] == proof["freeze_sha256"], "same frozen roles")
    files = ("protocol.json", "README.md", "run_directional.py", "audit_directional.py")
    freeze = {"study": plan["study"], "symmetric_receipt_sha256": receipt_pin,
              "symmetric_study_sha256": proof["study_sha256"], "symmetric_freeze_sha256": proof["freeze_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in files}}
    return source, freeze


def score(anchor, n, k, side):
    ratio = Q(anchor, n) if side == 0 else Q(n, anchor)
    return max(Q(1), ratio**2/k)


def calibrate(rows, k, side, arm):
    options = []
    for row in rows:
        anchors = [a[0] for a in row["anchors"]]
        if row["event"] and anchors[side] is not None and (arm != "matched" or None not in anchors):
            options.append((score(anchors[side], row["cycles"], k, side), row["row"]))
    value, witness = max(options, default=(None, None))
    return {"failure_count": len(options), "expansion_squared": value, "active_row": witness}


def interval(row, k, factors):
    l, u = (a[0] for a in row["anchors"])
    f0, f1 = factors
    return [l*l/(k*f0) if l is not None and f0 is not None else None,
            u*u*k*f1 if u is not None and f1 is not None else None]


def classify(squared, row):
    lo, hi = squared
    n = row["cycles"]**2
    if not row["event"]:
        return "runout_open" if hi is None else "runout_excluded" if n > hi else "runout_compatible"
    if hi is not None and n > hi:
        return "above_upper"
    if lo is not None and n < lo:
        return "below_lower"
    return "contained" if None not in squared else "partial" if lo is not None or hi is not None else "unavailable"


def transform(fold):
    programmes = fold["calibration_programmes"]
    k = Q(fold["factor_squared"])
    alternatives = {}
    for arm in ARMS:
        calibration = {key: [calibrate(fold["calibration"][key]["observations"], k, side, arm) for side in (0, 1)]
                       for key in programmes}
        factors = []
        for side in (0, 1):
            extrema = [calibration[key][side]["expansion_squared"] for key in programmes]
            factors.append(None if None in extrema else max(extrema))
        evaluation = []
        for row in fold["evaluation"]:
            bounds = interval(row, k, factors)
            evaluation.append({"row": row["row"], "life_bounds_squared": bounds, "classification": classify(bounds, row)})
        alternatives[arm] = {"calibration": calibration, "factors_squared": factors, "evaluation": evaluation}
    old_symmetric = fold["expansion_squared"]
    factors = alternatives["matched"]["factors_squared"]
    need((factors == [None, None] if old_symmetric is None else max(factors) == Q(old_symmetric)),
         "same combined expansion as symmetric predecessor")
    return alternatives


def middle(values):
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)
    return [ordered[(n-1)//2], ordered[n//2]]


def summarize(folds, source):
    report = {}
    for material, groups in folds.items():
        counts = {arm: Counter() for arm in ARMS}
        paired = Counter()
        width = {arm: [] for arm in ("symmetric", *ARMS)}
        reduction = {arm: [] for arm in ARMS}
        for programme, options in groups.items():
            earlier = source["folds"][material][programme]
            d = earlier["expansion_squared"]
            for arm, card in options.items():
                f = [Q(x) if x is not None else None for x in card["factors_squared"]]
                counts[arm]["programmes"] += 1
                counts[arm]["both_endpoints_calibrated_programmes"] += None not in f
                for row, prediction in zip(earlier["evaluation"], card["evaluation"], strict=True):
                    finite = None not in prediction["life_bounds_squared"]
                    result = prediction["classification"]
                    if not row["event"]:
                        counts[arm]["runouts"] += 1
                        counts[arm]["runout_compatible"] += result == "runout_compatible"
                        counts[arm]["runout_excluded"] += result == "runout_excluded"
                        continue
                    counts[arm]["failures"] += 1
                    counts[arm]["finite_failures"] += finite
                    counts[arm]["contained_failures"] += result == "contained"
                    counts[arm]["one_sided_failures"] += not finite and any(x is not None for x in prediction["life_bounds_squared"])
                    if d is None or any(a[0] is None for a in row["anchors"]):
                        counts[arm]["additional_finite_failures"] += finite
                        counts[arm]["additional_contained_failures"] += result == "contained"
                        continue
                    need(finite, "preserved matched evaluation support")
                    symmetric_sq = Q(d)**2
                    width_sq = f[0]*f[1]
                    width[arm].append(width_sq)
                    reduction[arm].append(symmetric_sq/width_sq)
                    if arm == "matched":
                        width["symmetric"].append(symmetric_sq)
                        paired["symmetric_contained"] += row["calibrated_status"] == "contained"
                    paired[f"{arm}_contained"] += result == "contained"
                    paired[f"{arm}_narrower"] += width_sq < symmetric_sq
                    paired[f"{arm}_wider"] += width_sq > symmetric_sq
        paired["failures"] = len(width["symmetric"])
        report[material] = {"all_supported": {arm: dict(values) for arm, values in counts.items()}, "paired": dict(paired),
                            "paired_width_inflation_squared_middle": {arm: middle(values) for arm, values in width.items()},
                            "paired_symmetric_over_width_squared_middle": {arm: middle(values)
                                                                           for arm, values in reduction.items()}}
    return report


def evaluate(source, marker):
    folds = {material: {programme: transform(row) for programme, row in group.items()}
             for material, group in source["folds"].items()}
    return marker | {"folds": folds, "summary": summarize(folds, source)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    source, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh directional calibration study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == freeze and digest(FREEZE) == args.freeze_sha256, "pinned directional calibration method")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256,
              "symmetric_study_sha256": freeze["symmetric_study_sha256"]}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(source, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned directional calibration outcome")
    if args.action == "replay":
        need(study.read_bytes() == encode(evaluate(source, marker)), "byte-identical directional calibration replay")
        print(args.study_sha256)
    else:
        from audit_directional import audit
        sys.stdout.buffer.write(encode(audit(source, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
