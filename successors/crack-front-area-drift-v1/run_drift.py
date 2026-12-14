"""Freeze and replay the exact ordered-area comparison with relative motion."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-area-order-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/crack-front-area-order-verification.json"
FILES = ("README.md", "protocol.json", "relative.py", "sharp_drift.py", "run_drift.py",
         "audit_drift.py", "tests/test_drift.py")

sys.path.insert(0, str(PARENT))
import run_order as parent
from run_order import counts, digest, encode, need, read, score_group
sys.path.pop(0)

from sharp_drift import optimize


def bind(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned ordered area receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset_doi"] == plan["dataset_doi"], "same GFRP archive")
    for name, pin in receipt["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged ordered area result {name}")
    design = read(PARENT / "protocol.json")
    parent.frozen(design, receipt["files_sha256"][f"successors/{PARENT.name}/freeze.json"])
    return parent.bind(design), read(PARENT / "results/study.json")


def projector(arms, radius, design, integrate=None):
    from area import area_interval

    def project(sites, width, fit, noise, first, last, vertices):
        admitted = {label: cap for label, cap in zip(arms, (2 * radius, radius * Q(design["drift_cap_per_radius"]), Q(0)), strict=True)
                    if label in vertices}
        arguments = sites, first, last, width, fit, noise, radius, admitted, area_interval
        return optimize(*arguments) if integrate is None else optimize(*arguments, integrate=integrate)

    return project


def matched_shared(rows):
    found = {"matched": 0, "independent_positive": 0, "bounded_drift_positive": 0, "shared_positive": 0,
             "shared_minus_independent_lower_sum_mm2": Q(0)}
    for row in rows:
        reports = row["intervals_mm2"]
        if "shared" not in reports or reports["shared"]["ordered"] is None:
            continue
        shared = reports["shared"]["ordered"]
        drift, broad = (reports[key]["ordered"] for key in ("bounded_drift", "independent"))
        need(broad[0] <= drift[0] <= shared[0] and shared[1] <= drift[1] <= broad[1], "nested translation hulls")
        found["matched"] += 1
        found["independent_positive"] += broad[0] > 0
        found["bounded_drift_positive"] += drift[0] > 0
        found["shared_positive"] += shared[0] > 0
        found["shared_minus_independent_lower_sum_mm2"] += shared[0] - broad[0]
    return found


def summary(rows, truth, arms):
    out = counts(rows, truth, arms)
    for label in arms:
        eligible = [o for row in rows if (o := row["intervals_mm2"].get(label)) is not None and o["ordered"] is not None]
        out[label].update(stationary_lowers=sum(c["stationary_cell_lower"] for c in eligible),
                          limiting_lower_shifts=sum(not c["lower_shift_admitted"] for c in eligible),
                          limiting_upper_shifts=sum(not c["upper_shift_admitted"] for c in eligible),
                          strictly_smaller_upper=sum(c["ordered"][1] < c["uncoupled"][1] for c in eligible))
    return out


def primary(folds, radius, arms):
    matched = [row["radii_mm"][radius] for row in folds["40_to_50_Nm"]["adjacent"]]
    fields = ("admitted", "ordered_covered", "matched_total_positive_lower", "ordered_positive_lower",
              "strict_lower_lifts", "stationary_lowers", "limiting_lower_shifts", "limiting_upper_shifts",
              "strictly_smaller_upper")
    result = {}
    for arm in arms:
        cards = [r["arms"][arm] for r in matched]
        n = sum(x["statuses"].get("bounded", 0) for x in cards)
        sums = {k: sum(a[k] for a in cards) for k in fields}
        sums["mean_lower_lift_mm2"] = sum(Q(a["lower_lift_sum_mm2"]) for a in cards) / n if n else None
        result[arm] = sums
    comparison = {k: sum(row["equal_shift_match"][k] for row in matched) for k in matched[0]["equal_shift_match"]}
    met = all(x["admitted"] == x["ordered_covered"] > 0 and x["mean_lower_lift_mm2"] > 0 for x in result.values())
    return {"radius_mm": radius, "criterion_met": met, "arms": result, "equal_shift_match": comparison}


def analyze(plan, source, pin):
    (design, ((api, (protocol, benchmark, _), area), _), preliminary), previous = source
    width = Q(design["span_mm"])
    frames, n = api.read_archive(protocol, benchmark, width)
    output = {}
    for name, fold in area["folds"].items():
        layout = fold["designs"]["area_fit_center_sites"]
        sites, fit = (tuple(map(Q, layout[k])) for k in ("sites_mm", "fit_rise_fall_diameter"))
        ids = [tuple(x["target"]) for x in layout["by_axial_error"][design["axial_error_mm"]]["cases"]]
        rows = []
        old, before = previous["folds"][name], preliminary["folds"][name]
        for (a, b), selected, unconditional in zip([*pairwise(ids), (ids[0], ids[-1])],
                [*old["adjacent"], old["first_to_last"]], [*before["adjacent"], before["first_to_last"]], strict=True):
            truth = frames[b][1] - frames[a][1]
            need(selected["earlier"] == list(a) and selected["later"] == list(b) and Q(selected["true_change_mm2"]) == truth,
                 "same ordered pair and source area change")
            radii = {}
            for label in design["radii_mm"]:
                group = score_group((frames[a][0], frames[b][0]), sites, width, fit, label, design,
                                    projector(plan["arms"], Q(label), design))
                roll = summary(group["rows"], truth, plan["arms"])
                for arm, stats in roll.items():
                    earlier = unconditional["radii_mm"][label]["summary"][arm]
                    need(stats["admitted"] == earlier["admitted"] and stats["uncoupled_bounded"] == earlier["bounded"] and
                         stats["uncoupled_width_sum_mm2"] == Q(earlier["width_sum_mm2"]), "same placement-only uncertainty")
                    if all(selected["front_members"]):
                        need(stats["ordered_covered"] == stats["admitted"], "every compatible archived change remains covered")
                shared = selected["radii_mm"][label]["arms"]["shared"]
                need(all(json.loads(encode(roll["shared"][k])) == shared[k] for k in shared), "exact shared order parity")
                radii[label] = {"nominal": group["nominal"]["intervals_mm2"], "arms": roll,
                    "equal_shift_match": matched_shared(group["rows"]), "scenarios": len(group["rows"]),
                    "scenarios_sha256": sha256(encode(group["rows"])).hexdigest()}
            rows.append({"earlier": a, "later": b, "front_members": selected["front_members"], "true_change_mm2": truth, "radii_mm": radii})
        output[name] = {"adjacent": rows[:-1], "first_to_last": rows[-1]}
    return {"version": plan["version"], "freeze_sha256": pin, "source_rows": n, "folds": output,
            "primary": primary(output, design["primary_radius_mm"], plan["arms"])}


def manifest(plan):
    return {"version": plan["version"], "before_first_ordered_relative_shift_scores": True,
            "files_sha256": {name: digest(HERE / name) for name in FILES}}


def frozen(plan, pin):
    p = HERE / "freeze.json"
    need(pin == digest(p) and read(p) == manifest(plan), "external pin and unchanged relative-shift method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def save(path, value):
        body = encode(value)
        if args.action == "replay":
            need(path.read_bytes() == body, f"exact replay {path.name}")
        else:
            with path.open("xb") as file:
                file.write(body)

    if args.action == "freeze":
        save(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    path = HERE / "results"
    if args.action == "capture":
        path.mkdir()
    save(path / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    payload = analyze(plan, source, pin)
    save(path / "study.json", payload)
    print(json.dumps({"status": "PASS", "criterion_met": payload["primary"]["criterion_met"], "study_sha256": digest(path / "study.json")}))


if __name__ == "__main__":
    main()
