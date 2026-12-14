"""Freeze and replay bounded retreat on the inherited optical pair cohort."""

import argparse
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import sys

from retreat import lower_coordinates, positive, threshold

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-area-drift-v1")
RECEIPT = OWNER/"docs/results/2026/11-26/crack-front-area-drift-verification.json"
FILES = ("README.md", "protocol.json", "retreat.py", "run_retreat.py", "audit_retreat.py", "tests/test_retreat.py")

sys.path.insert(0, str(PARENT))
import run_drift as prior
from run_drift import digest, encode, need, read, score_group
sys.path.pop(0)


def bind(plan):
    need(digest(RECEIPT) == plan["drift_receipt_sha256"], "pinned drift result")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset_doi"] == plan["dataset_doi"], "same GFRP archive")
    for rel, pin in receipt["files_sha256"].items():
        need(digest(OWNER/rel) == pin, f"unchanged drift evidence {rel}")
    inherited = read(PARENT/"protocol.json")
    prior.frozen(inherited, receipt["files_sha256"][f"successors/{PARENT.name}/freeze.json"])
    return prior.bind(inherited), read(PARENT/"results/study.json")


def inputs(bound):
    source, archived = bound
    (design, ((api, (protocol, benchmark, _), area), _), _), _ = source
    width = Q(design["span_mm"])
    frames, n = api.read_archive(protocol, benchmark, width)
    target = "40_to_50_Nm"
    layout = area["folds"][target]["designs"]["area_fit_center_sites"]
    sites, fit = (tuple(map(Q, layout[k])) for k in ("sites_mm", "fit_rise_fall_diameter"))
    ids = [tuple(r["target"]) for r in layout["by_axial_error"][design["axial_error_mm"]]["cases"]]
    sample = archived["folds"][target]
    pairs = []
    for (a, b), old in zip([*pairwise(ids), (ids[0], ids[-1])],
                           [*sample["adjacent"], sample["first_to_last"]], strict=True):
        observed = frames[b][1] - frames[a][1]
        need((list(a), list(b), observed) == (old["earlier"], old["later"], Q(old["true_change_mm2"]))
             and all(old["front_members"]), "same compatible high-moment archive pairs")
        pairs.append((a, b, frames[a][0], frames[b][0], observed, old["radii_mm"][design["primary_radius_mm"]]))
    return design, sites, fit, n, pairs


def summarize(rows, truth, arms):
    equal = [r for r in rows if r["shift_mm"][0] == r["shift_mm"][1]]
    output = {}
    for name in arms:
        cases = [r["intervals_mm2"][name] for r in rows if name in r["intervals_mm2"]]
        intervals = [r["ordered"] for r in cases if r["ordered"] is not None]
        matched = [r["intervals_mm2"][name] for r in equal]
        output[name] = {"admitted": len(cases), "bounded": len(intervals),
                        "covered": sum(lo <= truth <= hi for lo, hi in intervals),
                        "positive": sum(lo > 0 for lo, _ in intervals),
                        "sum_lower_mm2": sum(lo for lo, _ in intervals),
                        "equal_shift_injections": len(matched), "equal_shift_positive": sum(map(positive, matched))}
    return output


def pair(plan, design, sites, fit, archived):
    width, noise = Q(design["span_mm"]), Q(design["axial_error_mm"])
    radius_tag = design["primary_radius_mm"]
    r = Q(radius_tag)
    a, b, before, after, truth, past = archived
    arms = plan["translation_arms"]
    compare = prior.projector(arms, r, design)
    bands, nominal = {}, {}
    previous = None
    for label in plan["retreat_allowance_mm"]:
        margin = Q(label)

        def compute(sites, width, fit, noise, early, later, vertices):
            lifted = tuple(v+margin for v in later)
            return lower_coordinates(compare(sites, width, fit, noise, early, lifted, vertices), margin*width)

        group = score_group((before, after), sites, width, fit, radius_tag, design, compute)
        rows = group["rows"]
        pin = sha256(encode(rows)).hexdigest()
        if margin == 0:
            need(pin == past["scenarios_sha256"], "identical zero-retreat predecessor scenarios")
        if previous is not None:
            for old, new in zip(previous, rows, strict=True):
                for name in old["intervals_mm2"]:
                    p = old["intervals_mm2"][name]["ordered"]
                    q = new["intervals_mm2"][name]["ordered"]
                    need(p is None or (q is not None and q[0] <= p[0] <= p[1] <= q[1]), "feasible growth hulls nest with allowance")
        tallies = summarize(rows, truth, arms)
        need(all(row["covered"] == row["bounded"] == row["admitted"] for row in tallies.values()),
             "all inherited injections retain source area coverage")
        nominal[margin] = group["nominal"]["intervals_mm2"]
        bands[label] = {"scenarios": len(rows), "scenarios_sha256": pin, "nominal": nominal[margin], "arms": tallies}
        previous = rows

    @cache
    def point(margin):
        if margin in nominal:
            return nominal[margin]
        v = {name: None for name in arms}
        early = tuple(before.at(s) for s in sites)
        late = tuple(after.at(s)+margin for s in sites)
        return lower_coordinates(compare(sites, width, fit, noise, early, late, v), margin*width)

    step = Q(plan["nominal_critical_step_mm"])
    frontiers = {key: threshold(lambda margin: point(margin)[key], step, plan["nominal_search_max_steps"]) for key in arms}
    return {"earlier": a, "later": b, "truth_mm2": truth, "by_retreat_mm": bands, "positive_nominal_frontiers": frontiers}


def combined(selection, plan):
    merged = {}
    for label in plan["retreat_allowance_mm"]:
        output = {}
        for arm in plan["translation_arms"]:
            totals = [c["by_retreat_mm"][label]["arms"][arm] for c in selection]
            tally = {field: sum(c[field] for c in totals) for field in totals[0]}
            tally["mean_lower_mm2"] = tally.pop("sum_lower_mm2")/tally["bounded"]
            output[arm] = tally
        merged[label] = output
    return merged


def study(plan, bound, pin):
    design, sites, fit, n, pairs = inputs(bound)
    summary = [pair(plan, design, sites, fit, obj) for obj in pairs]
    return {"version": plan["version"], "freeze_sha256": pin, "source_rows": n,
            "adjacent": summary[:-1], "first_to_last": summary[-1], "primary": combined(summary[:-1], plan)}


def manifest(plan):
    return {"version": plan["version"], "before_first_retreat_outcomes": True,
            "files_sha256": {f: digest(HERE/f) for f in FILES}}


def frozen(plan, pin):
    path = HERE/"freeze.json"
    need(pin == digest(path) and read(path) == manifest(plan), "external pin and unchanged retreat method")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "capture", "replay"))
    p.add_argument("--freeze-sha256")
    args = p.parse_args()
    plan = read(HERE/"protocol.json")
    source = bind(plan)

    def save(path, obj):
        raw = encode(obj)
        if args.action == "replay":
            need(path.read_bytes() == raw, f"exact replay {path.name}")
        else:
            with path.open("xb") as f:
                f.write(raw)

    if args.action == "freeze":
        save(HERE/"freeze.json", manifest(plan))
        print(digest(HERE/"freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    out = HERE/"results"
    if args.action == "capture":
        out.mkdir()
    save(out/"first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    save(out/"study.json", study(plan, source, pin))
    print(json.dumps({"status": "PASS", "study_sha256": digest(out/"study.json")}))


if __name__ == "__main__":
    main()
