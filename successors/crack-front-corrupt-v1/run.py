"""Freeze and replay exact GFRP peak sets with an unidentified reading fault."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from faults import explanations, merge, witness


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-missing-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/crack-front-missing-verification.json"
FILES = ("README.md", "protocol.json", "faults.py", "run.py", "audit.py", "tests/test_faults.py")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned known-erasure receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["source"]["doi"] == plan["dataset_doi"], "accepted archive evidence")
    for name, pin in receipt["files_sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged erasure result {name}")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged erasure code {name}")
    spec = importlib.util.spec_from_file_location("bound_known_erasure", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    design = load(PARENT / "protocol.json")
    require(plan["corrupt_readings"] == 1 and design["dataset_doi"] == plan["dataset_doi"], "one unidentified fault")
    return parent, design, parent.bind(design), load(PARENT / "results/study.json")


def registered(parent_fold, card):
    return next(r["optimal"] for r in parent_fold["by_missing_count"][card["parent_missing"]]["designs"]
                if r["count"] == card["installed"])


def report_case(pattern, bad, fault, readings, sites, width, fit, scorer):
    options = explanations(readings, sites, width, fit, scorer)
    all_trusted = scorer(readings, sites, width, *fit)
    naive = all_trusted[:2] if all_trusted is not None else None
    return {"pattern": pattern, "bad_index": bad, "offset_mm": fault, "viable_omissions": list(options),
            "union_mm": merge(options.values()), "all_trusted_mm": naive,
            "known_position_mm": naive if bad is None else options.get(bad)}


def outcomes(plan, values, sites, width, fit, source):
    axial = fit[3]
    cases = []
    for pattern in plan["honest_error_patterns"]:
        observed = [v if pattern == "zero" else v + (-1 if i % 2 else 1) * axial for i, v in enumerate(values)]
        cases.append(report_case(pattern, None, Q(0), observed, sites, width, fit, source))
        for bad in range(len(sites)):
            for offset in map(Q, plan["injected_axial_offsets_mm"]):
                fault = observed.copy()
                fault[bad] += offset
                cases.append(report_case(pattern, bad, offset, fault, sites, width, fit, source))
    return cases


def metrics(items):
    def includes(interval, peak):
        return interval is not None and interval[0] <= peak <= interval[1]

    bounded = [(peak, case) for peak, case in items if case["union_mm"]]
    widths = [case["union_mm"][-1][1] - case["union_mm"][0][0] for _, case in bounded]
    return {"roles": len(items), "union_bounded": len(bounded),
            "union_covers": sum(any(includes(band, peak) for band in case["union_mm"]) for peak, case in bounded),
            "union_disconnected": sum(len(case["union_mm"]) > 1 for _, case in bounded),
            "true_fault_uniquely_identified": sum(case["viable_omissions"] == [case["bad_index"]] and case["bad_index"] is not None
                                                   for _, case in items),
            "all_trusted_bounded": sum(case["all_trusted_mm"] is not None for _, case in items),
            "all_trusted_covers": sum(includes(case["all_trusted_mm"], peak) for peak, case in items),
            "known_position_covers": sum(includes(case["known_position_mm"], peak) for peak, case in items),
            "maximum_hull_width_mm": max(widths, default=None)}


def case_groups(items):
    return {"controls": metrics([(p, c) for p, c in items if not c["offset_mm"]]),
            "injected": metrics([(p, c) for p, c in items if c["offset_mm"]]),
            "one_mm": metrics([(p, c) for p, c in items if abs(c["offset_mm"]) == 1]),
            "ten_mm": metrics([(p, c) for p, c in items if abs(c["offset_mm"]) == 10])}


def calculate(plan, bound, pin):
    previous, design, directed, old = bound
    width, spacing, axial = [Q(design[k]) for k in ("span_mm", "minimum_transverse_spacing_mm", "axial_error_mm")]
    fronts, rows = previous.archive(directed, width)
    folds = {}
    for key, source_fold in directed[2]["folds"].items():
        fit, reference = previous.fold_input(source_fold, axial)
        old_fold = old["folds"][key]
        need = old_fold["by_missing_count"]["2"]["first_qualifying_count"]
        layouts = {}
        for card in plan["tested_layouts"]:
            accepted = registered(old_fold, card)
            sites = list(map(Q, accepted["sites_mm"]))
            require(all(b - a >= spacing for a, b in zip(sites, sites[1:])) and 0 <= sites[0] < sites[-1] <= width,
                    "inherited physical probe geometry")
            example = witness(sites, width, fit)
            sharp = example["sharp_hull_width_mm"]
            a, b = example["shared_pair_omitted"]
            viable = explanations(example["readings_mm"], sites, width, fit, directed[0].peak_interval)
            require(a in viable and b in viable and max(high for _, high in viable.values()) - min(lo for lo, _ in viable.values()) == sharp,
                    "same observations attain the exact width")
            if card["parent_missing"] == "2":
                require(sharp == Q(accepted["sharp_width_mm"]), "same exact two-erasure width")
            profile_results, all_items = [], []
            for prior, archived in zip(reference["cases"], accepted["frames"], strict=True):
                identity = prior["target"]
                frame = fronts[tuple(identity)][0]
                peak = max(frame.extension)
                measurements = [frame.at(p) for p in sites]
                require(peak == Q(archived["peak_mm"]) and measurements == list(map(Q, archived["readings_mm"]))
                        and identity == archived["target"], "exact source peak and sparse readings")
                cases = outcomes(plan, measurements, sites, width, fit, directed[0].peak_interval)
                pairs = [(peak, c) for c in cases]
                summary = metrics(pairs)
                require(summary["maximum_hull_width_mm"] is None or summary["maximum_hull_width_mm"] <= sharp, "universal hull guarantee")
                require(not prior["whole_front_compatible"] or summary["union_covers"] == len(cases), "admitted profile coverage")
                profile_results.append({"target": identity, "whole_front_compatible": prior["whole_front_compatible"],
                                        "cases_sha256": sha256(encode(cases)).hexdigest(), "summary": summary})
                all_items.extend(pairs)
            layouts[card["name"]] = {"sites_mm": sites, "witness": example, "profiles": profile_results,
                                     "groups": case_groups(all_items)}
        folds[key] = {"minimum_installed_for_intact_width": need, "intact_three_width_mm": Q(reference["sharp_width_mm"]),
                      "layouts": layouts}
    high = folds["40_to_50_Nm"]
    qualified = high["layouts"]["unknown_fault_11"]
    metrics_11 = qualified["groups"]["injected"]
    criterion = (high["minimum_installed_for_intact_width"] == len(qualified["sites_mm"])
                 and qualified["witness"]["sharp_hull_width_mm"] <= high["intact_three_width_mm"]
                 and len(qualified["profiles"]) == 8 and metrics_11["union_covers"] == metrics_11["roles"])
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "source_rows": rows, "primary_criterion_met": criterion, "folds": folds}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_fault_scoring": True,
               "files_sha256": {p: digest(HERE / p) for p in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external freeze pin and unchanged corruption study")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()

    def retain(file, record):
        path, body = output / file, encode(record)
        if args.action == "capture":
            with path.open("xb") as stream:
                stream.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical replay {file}")
        return digest(path)

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    report = calculate(plan, bound, pin)
    print(json.dumps({"status": "PASS", "primary_criterion_met": report["primary_criterion_met"],
                      "study_sha256": retain("study.json", report)}))


if __name__ == "__main__":
    main()
