"""Bind the archived nominal fronts and export all pairwise area hulls."""

import argparse
from fractions import Fraction as Q
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-area-retreat-v1")
FILES = ("README.md", "protocol.json", "produce.py", "audit_pairs.py")
RECEIPT = OWNER/"docs/results/2026/11-26/crack-front-area-retreat-verification.json"

sys.path.insert(0, str(PARENT))
import run_retreat as parent
from run_retreat import digest, encode, need, read
from retreat import lower_coordinates
sys.path.pop(0)


def bind(plan):
    need(digest(RECEIPT) == plan["retreat_receipt_sha256"], "pinned nominal retreat result")
    r = read(RECEIPT)
    need(r["status"] == "PASS" and r["source"]["dataset_doi"] == plan["dataset_doi"], "same approved archive")
    for name, pin in r["files_sha256"].items():
        need(digest(OWNER/name) == pin, f"unchanged retreat evidence {name}")
    design = read(PARENT/"protocol.json")
    parent.frozen(design, r["files_sha256"][f"successors/{PARENT.name}/freeze.json"])
    need(design["retreat_allowance_mm"] == plan["retreat_per_transition_mm"], "registered retreat grid")
    return parent.inputs(parent.bind(design)), read(PARENT/"results/study.json")


def caps(radius, drift, steps):
    return {"independent": 2*radius, "bounded_drift": min(2*radius, drift*steps), "shared": Q(0)}


def export(plan, pin, source):
    from area import area_interval
    from sharp_drift import optimize

    (design, sites, fit, n, adjacent), prior = source
    width, noise = Q(design["span_mm"]), Q(design["axial_error_mm"])
    radius = Q(design["primary_radius_mm"])
    drift = radius*Q(design["drift_cap_per_radius"])
    ids = [adjacent[0][0], *(row[1] for row in adjacent[:-1])]
    curves = [adjacent[0][2], *(row[3] for row in adjacent[:-1])]
    need(len(ids) == 8 and ids == sorted(set(ids)) and {x[0] for x in ids} == {"DEM_02"}, "same one specimen and eight clock roles")
    reports = [tuple(curve.at(s) for s in sites) for curve in curves]
    pairs = []
    for i, j in combinations(range(len(ids)), 2):
        span = j-i
        models = caps(radius, drift, span)
        by_retreat = {}
        for label in plan["retreat_per_transition_mm"]:
            amount = span*Q(label)
            lifted = [r+amount for r in reports[j]]
            raw = optimize(sites, reports[i], lifted, width, fit, noise, radius, models, area_interval)
            result = lower_coordinates(raw, width*amount)
            pair = {k: r["ordered"] for k, r in result.items()}
            need(all(v is not None for v in pair.values()), "no incompatible nominal hull")
            if span == 1:
                older = prior["adjacent"][i]["by_retreat_mm"][label]["nominal"]
                need(all(json.loads(encode(interval)) == older[tag]["ordered"] for tag, interval in pair.items()), "exact adjacent parity")
            by_retreat[label] = pair
        pairs.append({"earlier_cycle": ids[i][1], "later_cycle": ids[j][1], "transitions": span,
                      "relative_cap_mm": models, "bounds_mm2": by_retreat})
    return {"kind": "projected_area_difference_hulls", "version": plan["version"], "freeze_sha256": pin,
            "evidence_use": "research_only", "dataset_doi": plan["dataset_doi"], "retreat_receipt_sha256": plan["retreat_receipt_sha256"],
            "specimen": "DEM_02", "moment_Nm": 50, "source_profile_rows": n, "area_unit": "mm2", "clock_unit": "cycle",
            "observed_span_mm": width, "probe_sites_mm": sites, "fit_rise_fall_diameter": fit,
            "axial_error_mm": noise, "camera_radius_mm": radius, "drift_per_transition_mm": drift,
            "retreat_per_transition_mm": plan["retreat_per_transition_mm"], "cycles": [c for _, c in ids], "pairs": pairs}


def frozen(plan, pin):
    file = HERE/"freeze.json"
    need(pin == digest(file) and read(file) == manifest(plan), "external pin and unchanged pair method")


def manifest(plan):
    return {"version": plan["version"], "before_first_pair_bounds": True,
            "files_sha256": {f: digest(HERE/f) for f in FILES}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    source = bind(plan)

    def save(path, content):
        body = encode(content)
        if args.action == "replay":
            need(path.read_bytes() == body, f"byte-identical replay {path.name}")
        else:
            with path.open("xb") as stream:
                stream.write(body)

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
    result = out/"pair-bounds.json"
    save(result, export(plan, pin, source))
    print(json.dumps({"status": "PASS", "pair_bounds_sha256": digest(result)}))


if __name__ == "__main__":
    main()
