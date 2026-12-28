"""Freeze and replay the shared coupon-coordinate comparison."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("gfrp-axial-frame-drive-v1")
sys.path.insert(0, str(PREVIOUS))
import run_offsets as parent
from run_offsets import claim, digest, encode, need, read
from drive import envelope_cells
from shared import Chain, compare

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "shared.py", "run_shared.py", "audit_shared.py", "tests/test_shared.py")
RECEIPT = OWNER / "docs/results/2026/11-28/gfrp-axial-frame-drive-verification.json"
ROSTER = {"DEM_03": (10010, 51010), "DEM_04": (10005, 50005, 150005)}


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned axial-frame receipt")
    accepted = read(RECEIPT)
    need(accepted["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in accepted["files_sha256"].items()),
         "unchanged axial-frame evidence")
    inputs, strip, expected = parent.bind()
    pin = accepted["files_sha256"][str((PREVIOUS / "results/study.json").relative_to(OWNER))]
    inherited = parent.recorded(parent.admit(expected, accepted["freeze_sha256"]), pin)
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": pin, "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return inputs, strip, inherited, freeze


def measurements(inputs, strip, reader):
    _, bridge, _, fronts, *_ = inputs
    start, end = map(Q, bridge["reinforcement_transverse_strip_mm"])
    limit = Q(bridge["reinforcement_front_extension_mm"])
    groups, detail = {}, {}
    for name, cycles in ROSTER.items():
        intervals = list(pairwise(cycles))
        prior = [r for r in strip["specimens"][name] if r["both_observed_strips_before_edge"]]
        need([list(w) for w in intervals] == [r["cycles"] for r in prior], "every accepted pre-edge interval")
        profiles = [reader(fronts[name][n]) for n in cycles]
        grids = [{start, end} | {y for y in p.positions if start < y < end} for p in profiles]
        clearance = tuple(limit - max(p.at(y) for y in points) for p, points in zip(profiles, grids, strict=True))
        need(min(clearance) > 0, "original fronts all before reinforcement")
        bounds, counts = [], []
        spans = tuple(b - a for a, b in intervals)
        for (a, b), (p, q), n, reference in zip(pairwise(profiles), pairwise(grids), spans, prior, strict=True):
            rates = [(b.at(y) - a.at(y)) / n for y in p | q]
            extrema = min(rates), max(rates)
            need(extrema == tuple(map(Q, reference["observed_rate_range_mm_per_cycle"])),
                 "unchanged observed whole-strip rate")
            bounds.append(extrema)
            counts.append(len(rates))
        groups[name] = Chain(tuple(bounds), spans, clearance)
        detail[name] = {"cycles": cycles, "clearances_mm": clearance, "rate_bounds_mm_per_cycle": bounds,
                        "front_rows": sum(len(f.positions) for f in profiles), "merged_strip_knots": sum(counts)}
    return groups, detail


def donor_sets(rates):
    yield "all", rates
    for omitted in sorted(rates):
        yield omitted, {name: track for name, track in rates.items() if name != omitted}


def compute(inputs, strip, inherited, marker):
    source = inputs[2]
    reader = parent.parent.original.spatial.parent.fronts.read
    chains, detail = measurements(inputs, strip, lambda p: reader(p, False))
    arms = {}
    for omitted, tracks in donor_sets(source["rates"]):
        cells = list(envelope_cells(source["centers"], tracks, source["width"]))
        arms[omitted] = {"included_coupons": sorted(tracks), **compare(cells, chains)}
    control = arms["all"]["individual_minima"]["DEM_04"]
    prev = inherited["before_edge"]
    need(Q(prev["radius_mm"]) == control["radius_mm"] and prev["attained"] == control["attained"],
         "reproduces full-coupon DEM_04 bound and edge attainment")
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"], "chains": detail,
            "energy_centers_J_m2": source["centers"], "nominal_strip_mm": strip["nominal_strip_mm"], "arms": arms}


def admit(expected, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == expected, "externally pinned shared-drive method")
    return {"study": expected["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned shared-drive result")
    return read(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh shared-drive study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = compute(*inputs, marker)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical shared-drive replay")
    print(digest(path))


if __name__ == "__main__":
    main()
