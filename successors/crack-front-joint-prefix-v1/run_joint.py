"""Publish an exact, measurement-bound joint front prefix study."""

import argparse
from fractions import Fraction as Q
from itertools import accumulate
import json
from pathlib import Path
import sys

from joint import interval, sites_and_heights

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PAIR = HERE.with_name("crack-front-pair-bounds-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/crack-front-pair-bounds-verification.json"
FILES = ("README.md", "protocol.json", "joint.py", "run_joint.py", "audit_joint.py", "tests/test_joint.py")
sys.path.insert(0, str(PAIR))
import produce as parent
from produce import digest, encode, need, read
sys.path.pop(0)


def bind(plan):
    need(digest(RECEIPT) == plan["pair_receipt_sha256"], "pinned pair geometry receipt")
    card = read(RECEIPT)
    need(card["status"] == "PASS", "approved two-frame comparison evidence")
    for name, pin in card["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged pair capture {name}")
    row = OWNER / card["artifact"]["path"]
    need(digest(row) == card["artifact"]["sha256"], "pinned exact pair bounds")
    inherited = read(PAIR / "protocol.json")
    parent.frozen(inherited, card["freeze_sha256"])
    source, _ = parent.bind(inherited)
    artifact = read(row)
    need(artifact["freeze_sha256"] == card["freeze_sha256"] and
         all(abs(Q(d)) <= Q(artifact["drift_per_transition_mm"]) for d in plan["linear_drift_mm_per_transition"]),
         "same pair model with only allowed transition drift")
    return source, artifact, digest(row)


def study(plan, pin, bound):
    (design, sites, fit, _, previous), payload, parent_pin = bound
    width, error, box = (Q(design[k]) for k in ("span_mm", "axial_error_mm", "primary_radius_mm"))
    adjacent = previous[:-1]
    frames = [a[2] for a in adjacent] + [adjacent[-1][3]]
    cycles = [a[0][1] for a in adjacent] + [adjacent[-1][1][1]]
    need(cycles == payload["cycles"] and len(cycles) == 8, "same observed issue clock")
    reports = [tuple(frame.at(x) for x in sites) for frame in frames]
    exact = list(accumulate((p[4] for p in adjacent), initial=Q(0)))
    pair_bounds = {r["later_cycle"]: r["bounds_mm2"] for r in payload["pairs"] if r["earlier_cycle"] == cycles[0]}
    levels = payload["retreat_per_transition_mm"]
    cards = {}
    for tag in plan["linear_drift_mm_per_transition"]:
        drift = Q(tag)
        rates = cards[tag] = {}
        for label in levels:
            retreat = Q(label)
            points = sites_and_heights(sites, reports, drift, retreat, (fit[0]-fit[1])/2)
            records = []
            for j, cycle in enumerate(cycles[1:], 1):
                arguments = (points[:j+1], width, fit, error, box, drift, retreat)
                paired = interval(*arguments, joint=False)
                joint = interval(*arguments, joint=True)
                old = pair_bounds[cycle][label]
                baseline = tuple(map(Q, old["bounded_drift" if drift else "shared"]))
                if paired["status"] == "bounded":
                    a,b = paired["area_interval_mm2"]
                    need(baseline[0] <= a <= b <= baseline[1] and (drift or (a,b) == baseline),
                         "conditional endpoint lies in the continuous pair comparison")
                if joint["status"] == "bounded":
                    a,b = joint["area_interval_mm2"]
                    lo,hi = paired["area_interval_mm2"]
                    need(lo <= a <= b == hi, "joint lower tightens and the sharp upper remains fixed")
                    if drift == 0:
                        need(a <= exact[j] <= b, "nominal archival area remains covered")
                if j == 1:
                    need(encode(paired) == encode(joint), "the first joint prefix is precisely one pair")
                records.append({"issue_cycle": cycle, "endpoint": paired, "joint": joint})
            rates[label] = records
    return {"kind": "joint_projected_area_prefix_hulls", "version": plan["version"], "freeze_sha256": pin,
            "paired_artifact_sha256": parent_pin, "dataset_doi": payload["dataset_doi"], "evidence_use": "research_only",
            "specimen": payload["specimen"], "moment_Nm": payload["moment_Nm"], "span_mm": width, "area_unit": "mm2",
            "clock_unit": "cycle", "cycles": cycles, "probe_sites_mm": sites, "fit_rise_fall_diameter": fit,
            "camera_radius_mm": box, "axial_error_mm": error, "retreat_per_transition_mm": levels, "by_drift": cards}


def manifest(plan):
    return {"version": plan["version"], "before_first_joint_prefix_estimates": True,
            "files_sha256": {f: digest(HERE / f) for f in FILES}}


def frozen(plan, pin):
    path = HERE / "freeze.json"
    need(digest(path) == pin and read(path) == manifest(plan), "external pin and unchanged joint method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def save(path, data):
        body = encode(data)
        if args.action == "replay":
            need(path.read_bytes() == body, f"byte-identical {path.name}")
        else:
            with path.open("xb") as output:
                output.write(body)

    if args.action == "freeze":
        file = HERE / "freeze.json"
        save(file, manifest(plan))
        print(digest(file))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    target = HERE / "results"
    if args.action == "capture":
        target.mkdir()
    save(target / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    body = target / "prefix-bounds.json"
    save(body, study(plan, pin, source))
    print(json.dumps({"status": "PASS", "prefix_bounds_sha256": digest(body)}))


if __name__ == "__main__":
    main()
