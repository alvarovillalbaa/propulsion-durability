"""Seal, capture and replay the axial frame-offset sensitivity."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-strip-drive-v1.0.1")
sys.path.insert(0, str(PARENT))
import run_corrected as parent
from run_corrected import claim, digest, encode, need, read
from drive import envelope_cells
from offsets import best, fixed_drift

RECEIPT = OWNER / "docs/results/2026/11-27/gfrp-strip-drive-verification.json"
METHOD = ("README.md", "protocol.json", "offsets.py", "run_offsets.py", "audit_offsets.py", "tests/test_offsets.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned strip-drive receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "unchanged parent evidence")
    _, inputs, original, parent_freeze = parent.bind()
    pin = receipt["freeze_sha256"]
    parent_pin = receipt["files_sha256"][str((PARENT / "results/study.json").relative_to(OWNER))]
    path = parent.result(parent.marker(parent_freeze, pin), parent_pin,
                         original | {"study": parent_freeze["study"], "freeze_sha256": pin})
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": parent_pin, "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return inputs, read(path), freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned frame-offset method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original frame-offset capture")
    need(digest(path) == pin, "externally pinned frame-offset outcome")
    return read(path)


def measurements(inputs, prior, reader):
    _, bridge, _, fronts, *_ = inputs
    joint = prior["joint_pre_edge"]["DEM_04"]
    cycles = (10005, 50005, 150005)
    intervals = list(pairwise(cycles))
    need([list(window) for window in intervals] == joint["cycles"], "both previously admitted DEM_04 intervals")
    spans = tuple(b - a for a, b in intervals)
    a, b = map(Q, bridge["reinforcement_transverse_strip_mm"])
    edge = Q(bridge["reinforcement_front_extension_mm"])
    frames = tuple(reader(fronts["DEM_04"][n]) for n in cycles)
    grids = [{a, b} | {y for y in f.positions if a < y < b} for f in frames]
    clearances = tuple(edge - max(f.at(y) for y in grid) for f, grid in zip(frames, grids, strict=True))
    need(all(c > 0 for c in clearances), "every original front stays before the edge")
    bounds = []
    count = 0
    for (left, right), (p, q), span in zip(pairwise(frames), pairwise(grids), spans, strict=True):
        values = [(right.at(y) - left.at(y)) / span for y in p | q]
        bounds.append((min(values), max(values)))
        count += len(values)
    previous = prior["specimens"]["DEM_04"]
    need(all(row["both_observed_strips_before_edge"] and tuple(map(Q, row["observed_rate_range_mm_per_cycle"])) == rates
             for row, rates in zip(previous[:2], bounds, strict=True)), "unchanged archived strip rates")
    return cycles, spans, clearances, bounds, sum(len(f.positions) for f in frames), count


def compute(inputs, prior, marker):
    _, bridge, source, *_ = inputs
    reader = parent.original.spatial.parent.fronts.read
    cycles, spans, clearances, observed, rows, knots = measurements(inputs, prior, lambda p: reader(p, False))
    cells = list(envelope_cells(source["centers"], source["rates"], source["width"]))
    drift = prior["joint_pre_edge"]["DEM_04"]["best_uniform_rate_correction"]
    previous = Q(drift["signed_mm_per_cycle"]), Q(drift["energy_J_m2"])
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"],
            "specimen": "DEM_04", "cycles": cycles, "strip_mm": bridge["reinforcement_transverse_strip_mm"],
            "minimum_uncorrected_edge_clearances_mm": clearances, "observed_rate_bounds_mm_per_cycle": observed,
            "front_rows": rows, "merged_strip_knots": knots, "envelope_cells": len(cells),
            "unrestricted_axial": best(cells, observed, spans, clearances, guard=False),
            "before_edge": best(cells, observed, spans, clearances, guard=True),
            "inherited_constant_rate_correction": {
                "rate_mm_per_cycle": previous[0],
                "unrestricted_axial": fixed_drift(*previous, observed, spans, clearances, guard=False),
                "before_edge": fixed_drift(*previous, observed, spans, clearances, guard=True),
            }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    inputs, prior, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh frame-offset method")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = compute(inputs, prior, marker)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical frame-offset replay")
    print(digest(path))


if __name__ == "__main__":
    main()
