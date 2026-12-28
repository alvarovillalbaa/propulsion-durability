"""Test GFRP coupon transfer under bounded transverse registration errors."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-shared-drive-v1")
WINDOW = HERE.with_name("gfrp-slowdown-registration-v1") / "registration.py"
sys.path[:0] = [str(PARENT), str(WINDOW.parent)]
import run_shared as parent
from run_shared import ROSTER, claim, digest, donor_sets, encode, need, read
from drive import envelope_cells
from registration import locations, windows
from shared import Chain, compare

METHOD = ("README.md", "protocol.json", "run_robust.py", "audit_robust.py")
RECEIPT = OWNER / "docs/results/2026/11-28/gfrp-shared-drive-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
COMMON = "common_within_specimen"
INDEPENDENT = "independent_by_frame"


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"]
         and digest(WINDOW) == plan["window_solver_sha256"], "pinned shared-drive receipt and translated-window method")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "exact shared-drive artifacts")
    inputs, strip, _, prior_freeze = parent.bind()
    target = PARENT.relative_to(OWNER).as_posix()
    prior_pin = receipt["files_sha256"][f"{target}/results/study.json"]
    saved = parent.recorded(parent.admit(prior_freeze, receipt["files_sha256"][f"{target}/freeze.json"]), prior_pin)
    radii = tuple(map(Q, plan["transverse_radii_mm"]))
    need(radii[0] == 0 and all(a < b for a, b in pairwise(radii))
         and plan["shift_models"] == [COMMON, INDEPENDENT], "ordered registered transverse sensitivities")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": prior_pin, "window_solver_sha256": plan["window_solver_sha256"],
              "files_sha256": {path: digest(HERE / path) for path in METHOD}}
    return (radii, inputs, strip, saved), freeze


def frames(inputs, reader):
    return {name: tuple(reader(inputs[3][name][i]) for i in cycles) for name, cycles in ROSTER.items()}


def geometry(curves, strip_edges, edge, radius, mode, spans):
    start, stop = strip_edges
    lo, hi = start - radius, stop + radius
    grid = []
    clearances = []
    for curve in curves:
        need(curve.positions[0] <= lo < hi <= curve.positions[-1], "entire translated strip supported by each image")
        points = {lo, hi, *(y for y in curve.positions if lo < y < hi)}
        grid.append(points)
        clearances.append(edge - max(curve.at(p) for p in points))
    bounds, interval_records = [], []
    for (a, b), (a_grid, b_grid), n in zip(pairwise(curves), pairwise(grid), spans, strict=True):
        if mode == COMMON:
            nodes = sorted(a_grid | b_grid)
            differences = [(b.at(y) - a.at(y), y) for y in nodes]
            lower = min(differences)
            upper = min((-value, y) for value, y in differences)
            extrema = [(value, min(max(y, start), stop), (y, y)) for value, y in (lower, upper)]
        else:
            nodes = locations((a, b), radius, strip_edges)
            extrema = []
            for weights in ((-1, 1), (1, -1)):
                first = windows(a, weights[0], radius, nodes)
                second = windows(b, weights[1], radius, nodes)
                extrema.append(min((v + w, y, (u, x)) for y, (v, u), (w, x) in zip(nodes, first, second, strict=True)))
        low, high = extrema[0][0] / n, -extrema[1][0] / n
        bounds.append((low, high))
        interval_records.append({"rate_range_mm_per_cycle": [low, high], "event_coordinates": len(nodes),
                                 "extrema": [{"nominal_y_mm": y, "source_y_mm": selected}
                                             for _, y, selected in extrema]})
    return Chain(tuple(bounds), spans, tuple(clearances)), interval_records


def source_geometry(inputs, strip, by_specimen, radius, mode):
    _, bridge, *_ = inputs
    edges = tuple(map(Q, bridge["reinforcement_transverse_strip_mm"]))
    need(edges == tuple(map(Q, strip["nominal_strip_mm"])), "inherited nominal strip")
    limit = Q(bridge["reinforcement_front_extension_mm"])
    groups, records = {}, {}
    for name, curves in by_specimen.items():
        spans = tuple(b - a for a, b in pairwise(ROSTER[name]))
        chain, intervals = geometry(curves, edges, limit, radius, mode, spans)
        groups[name] = chain
        records[name] = {"clearances_mm": chain.clearances, "intervals": intervals}
    return groups, records


def compute(args, marker):
    radii, inputs, strip, original = args
    source = inputs[2]
    reader = parent.parent.parent.original.spatial.parent.fronts.read
    by_specimen = frames(inputs, lambda p: reader(p, False))
    coupon_cases = {label: (sorted(used), list(envelope_cells(source["centers"], used, source["width"])))
                    for label, used in donor_sets(source["rates"])}
    cases = {}
    for radius in radii:
        modes = (COMMON, INDEPENDENT) if radius else (COMMON,)
        cases[str(radius)] = {}
        for mode in modes:
            groups, observations = source_geometry(inputs, strip, by_specimen, radius, mode)
            arms = {label: {"included_coupons": included, **compare(cells, groups)}
                    for label, (included, cells) in coupon_cases.items()}
            if radius == 0:
                need(encode(arms) == encode(original["arms"]), "exact nominal radius and coupon-case parity")
            cases[str(radius)][mode] = {"observations": observations, "arms": arms}
    return marker | {"nominal_strip_mm": strip["nominal_strip_mm"], "roster": ROSTER,
                     "energy_centers_J_m2": source["centers"], "transverse_cases": cases}


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned transverse study")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned transverse outcome")
    return read(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    inputs, freeze = bind()
    if args.action == "seal":
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
        claim(OUT / "study.json", compute(inputs, marker))
    else:
        saved = recorded(marker, args.study_sha256)
        need(encode(saved) == encode(compute(inputs, marker)), "byte-identical transverse replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
