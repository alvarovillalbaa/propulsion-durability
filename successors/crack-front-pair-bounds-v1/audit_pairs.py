"""Verify all exported pair bounds with alternative quadrature and coverage."""

import argparse
from fractions import Fraction as Q
from itertools import accumulate, combinations
import json
import sys

from produce import HERE, PARENT, bind, digest, encode, frozen, need, read

OLDER = PARENT.with_name("crack-front-area-drift-v1")
sys.path.insert(0, str(OLDER))
from audit_drift import excluded_intervals, interpolate, verify_witnesses
from sharp_drift import optimize
sys.path.pop(0)


def verify(plan, pin, source, payload):
    from area import area_interval

    (design, sites, fit, n, ordered), _ = source
    adjacent = ordered[:-1]
    width, axial = Q(design["span_mm"]), Q(design["axial_error_mm"])
    box = Q(design["primary_radius_mm"])
    drift = box*Q(design["drift_cap_per_radius"])
    cycles = [pair[0][1] for pair in adjacent]+[adjacent[-1][1][1]]
    curves = [pair[2] for pair in adjacent]+[adjacent[-1][3]]
    truth = list(accumulate((pair[4] for pair in adjacent), initial=Q(0)))
    header = {k: v for k, v in payload.items() if k != "pairs"}
    exact = {"kind": "projected_area_difference_hulls", "version": plan["version"], "freeze_sha256": pin,
             "evidence_use": "research_only", "dataset_doi": plan["dataset_doi"], "retreat_receipt_sha256": plan["retreat_receipt_sha256"],
             "specimen": "DEM_02", "moment_Nm": 50, "source_profile_rows": n, "area_unit": "mm2", "clock_unit": "cycle",
             "observed_span_mm": width, "probe_sites_mm": sites, "fit_rise_fall_diameter": fit, "axial_error_mm": axial,
             "camera_radius_mm": box, "drift_per_transition_mm": drift, "retreat_per_transition_mm": plan["retreat_per_transition_mm"], "cycles": cycles}
    need(json.loads(encode(exact)) == header, "asset, units and source-only header")
    wins = bounds = 0
    for (i, j), row in zip(combinations(range(len(cycles)), 2), payload["pairs"], strict=True):
        hops = j-i
        limits = {"independent": 2*box, "bounded_drift": min(2*box, sum(drift for _ in range(hops))), "shared": Q(0)}
        need((row["earlier_cycle"], row["later_cycle"], row["transitions"], row["relative_cap_mm"]) ==
             (cycles[i], cycles[j], hops, json.loads(encode(limits))), "ordered cycle positions and cumulative drift")
        need(row["bounds_mm2"].keys() == set(plan["retreat_per_transition_mm"]), "complete registered allowance grid")
        early = [curves[i].at(x) for x in sites]
        for key, intervals in row["bounds_mm2"].items():
            extra = Q(key)*hops
            late = [curves[j].at(x)+extra for x in sites]
            fit_bounds = optimize(sites, early, late, width, fit, axial, box, limits, area_interval,
                                  domain=excluded_intervals, integrate=interpolate)
            wins += verify_witnesses(fit_bounds, sites, early, late, width, fit, axial, limits, box)
            need(intervals.keys() == limits.keys(), "three registration models")
            for label, result in fit_bounds.items():
                lo, hi = (x-extra*width for x in result["ordered"])
                need([lo, hi] == list(map(Q, intervals[label])) and lo <= truth[j]-truth[i] <= hi,
                     "exact alternative integration with archival coverage")
                bounds += 1
    return {"pairs": len(payload["pairs"]), "covered_intervals": bounds, "placement_witnesses": wins}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze-sha256", required=True)
    args = p.parse_args()
    pin = args.freeze_sha256
    plan = read(HERE/"protocol.json")
    frozen(plan, pin)
    source = bind(plan)
    file = HERE/"results/pair-bounds.json"
    need(read(file.with_name("first-attempt.json")) == {"exclusive": True, "freeze_sha256": pin}, "verified first frozen producer capture")
    stats = verify(plan, pin, source, read(file))
    print(json.dumps({"status": "PASS", "pair_bounds_sha256": digest(file), **stats}))


if __name__ == "__main__":
    main()
