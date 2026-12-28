"""Identify lower life calibration bounds under the Opole survival constraints."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
RECEIPT = OWNER / "docs/results/2026/12-03/opole-directional-calibration-verification.json"
SYMMETRIC = "successors/opole-programme-calibration-v1/results/study.json"
DIRECTIONAL = "successors/opole-directional-calibration-v1.0.1/results/study.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, value):
    with path.open("xb") as file:
        file.write(encode(value))


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["directional_receipt_sha256"]
    need(pin == digest(RECEIPT) and receipt["byte_identical_replay"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS",
         "verified directional calibration")
    sources = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, expected in sources.items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined verified input")
    source, baseline = read(OWNER / SYMMETRIC), read(OWNER / DIRECTIONAL)
    need(sources[DIRECTIONAL] == receipt["study_sha256"] and sources[SYMMETRIC] == baseline["symmetric_study_sha256"],
         "same directional and symmetric calibration inputs")
    files = ("protocol.json", "README.md", "run_censored_lower.py", "audit_censored_lower.py")
    freeze = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in files}}
    return source, baseline, freeze


def programme(rows, k):
    failures, runouts = [], []
    for row in rows:
        anchor = row["anchors"][0][0]
        if anchor is None:
            continue
        score = max(Q(1), (Q(anchor) / Q(row["cycles"])) ** 2 / k)
        (failures if row["event"] else runouts).append((score, row["row"]))
    exact, failure_row = max(failures, default=(None, None))
    stops, stop_row = max(runouts, default=(Q(1), None))
    minimum = max(Q(1), exact or Q(1))
    maximum = max(minimum, stops)
    return {"supported_failures": len(failures), "supported_runouts": len(runouts),
            "failure_only_expansion_squared": exact, "active_failure_row": failure_row,
            "expansion_range_squared": [minimum, maximum] if failures or runouts else None,
            "active_stop_row": stop_row if maximum > minimum else None}


def classify(row, low, high):
    observed = Q(row["cycles"]) ** 2
    if observed >= high:
        return "observed_reaches_every_lower_endpoint"
    if row["event"]:
        return "below_every_lower_endpoint" if observed < low else "depends_on_calibration_lives"
    return "unresolved_runout"


def predict(row, k, previous, expansion):
    anchor = row["anchors"][0][0]
    interval = baseline = None
    status = "missing_lower_anchor" if anchor is None else "missing_calibration_programme"
    if anchor is not None and expansion is not None:
        high, low = (Q(anchor) ** 2 / (k * d) for d in expansion)
        interval = [low, high]
        status = classify(row, low, high)
    if anchor is not None and previous is not None:
        baseline = Q(anchor) ** 2 / (k * previous)
    return {"row": row["row"], "status": status, "lower_endpoint_range_squared_cycles": interval,
            "failure_only_lower_squared_cycles": baseline,
            "failure_only_status": classify(row, baseline, baseline) if baseline is not None else "unavailable"}


def summarize(stats, output, records):
    expansion = output["expansion_range_squared"]
    stats["programme_folds"] += 1
    stats["failure_only_supported_folds"] += output["failure_only_expansion_squared"] is not None
    stats["survival_supported_folds"] += expansion is not None
    stats["uncertain_expansion_folds"] += expansion is not None and expansion[0] < expansion[1]
    for row, prediction in zip(records, output["evaluation"], strict=True):
        population = "failures" if row["event"] else "runouts"
        stats[f"{population}_total"] += 1
        stats[f"{population}_{prediction['status']}"] += 1
        old = prediction["failure_only_lower_squared_cycles"]
        bounds = prediction["lower_endpoint_range_squared_cycles"]
        if old is None:
            stats[f"{population}_newly_supported"] += bounds is not None
        else:
            stats[f"{population}_paired"] += 1
            stats[f"{population}_reduced_conservative_endpoint"] += bounds[0] < old


def evaluate(source, baseline, marker):
    output = {}
    summary = {}
    for material, groups in source["folds"].items():
        folds = output[material] = {}
        stats = Counter()
        for held, fold in groups.items():
            k = Q(fold["factor_squared"])
            calibration = {key: programme(fold["calibration"][key]["observations"], k)
                           for key in fold["calibration_programmes"]}
            exact = [r["failure_only_expansion_squared"] for r in calibration.values()]
            previous = max(exact) if None not in exact else None
            early = baseline["folds"][material][held]["endpoint_inclusive"]["factors_squared"][0]
            need(previous == (Q(early) if early is not None else None), "recovered failure-only lower expansion")
            possible = [r["expansion_range_squared"] for r in calibration.values()]
            expansion = [max(col) for col in zip(*possible, strict=True)] if None not in possible else None
            trial = folds[held] = {"calibration": calibration, "failure_only_expansion_squared": previous,
                                  "expansion_range_squared": expansion,
                                  "evaluation": [predict(row, k, previous, expansion) for row in fold["evaluation"]]}
            summarize(stats, trial, fold["evaluation"])
        summary[material] = dict(stats)
    return marker | {"folds": output, "summary": summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    source, baseline, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh censoring study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == freeze and digest(FREEZE) == args.freeze_sha256, "pinned censoring method")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(source, baseline, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned censoring outcome")
    if args.action == "replay":
        need(study.read_bytes() == encode(evaluate(source, baseline, marker)), "byte-identical censoring replay")
        print(args.study_sha256)
    else:
        from audit_censored_lower import audit, audit_controls
        result = read(study)
        report = audit(source, baseline, result, marker)
        report["rejected_controls"] = audit_controls(source, baseline, result, marker)
        sys.stdout.buffer.write(encode(report | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
