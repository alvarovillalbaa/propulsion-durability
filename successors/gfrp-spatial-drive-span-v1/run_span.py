"""Compare GFRP front differences against the whole coupon rate projection."""

from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
AFFINE = HERE.with_name("gfrp-affine-registration-v1")
sys.path.insert(0, str(AFFINE))
import study as affine
from study import arguments, claim, digest, encode, need, read
from width import difference, robust_cover
from drive import envelope_cells, merged

METHOD = ("README.md", "protocol.json", "run_span.py", "audit_span.py")
OUT = HERE/"results"
FREEZE = HERE/"freeze.json"
RECEIPT = OWNER/"docs/results/2026/11-28/gfrp-affine-registration-verification.json"


def bind():
    plan = read(HERE/"protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned registration and reading-error proof")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER/path) == h for path,h in receipt["files_sha256"].items()),
         "unchanged affine analysis")
    paths = AFFINE.relative_to(OWNER).as_posix()
    inherited, parent_freeze = affine.bind()
    pins = receipt["files_sha256"]
    parent_mark = affine.admitted(parent_freeze, pins[f"{paths}/freeze.json"])
    prior = affine.recorded(parent_mark, pins[f"{paths}/results/study.json"])
    (_, geometry, *_), _ = affine.previous.bind()
    coupons = geometry[1][2]
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": pins[f"{paths}/results/study.json"],
              "files_sha256": {name: digest(HERE/name) for name in METHOD}}
    return (plan, inherited, prior, coupons), freeze


def support(coupons):
    cells = list(envelope_cells(coupons["centers"], coupons["rates"], coupons["width"]))
    rate_segments = merged([(min(lo), max(hi)) for _, _, lo, hi in cells])
    energy_segments = merged([(a,b) for a,b,_,_ in cells])
    need(len(rate_segments) == 1, "connected rate projection for exact clipping")
    bottom, top = rate_segments[0]
    endpoint_rows = [(e, u, v) for a,b,lo,hi in cells for e,u,v in zip((a,b),lo,hi,strict=True)]
    low_energy = min(e for e, u, _ in endpoint_rows if u == bottom)
    high_energy = min(e for e, _, v in endpoint_rows if v == top)
    best = min(endpoint_rows, key=lambda row: (row[1]-row[2],row[0]))
    return {"rate_interval_mm_per_cycle": (bottom, top), "energy_support_J_m2": energy_segments,
            "low_rate_energy_J_m2": low_energy, "high_rate_energy_J_m2": high_energy,
            "max_single_band": best, "affine_cells": len(cells)}


def minimum_error(width, elapsed, rate_span):
    return max(Q(0), (width-elapsed*rate_span)/4)


def execute(bound, marker):
    plan, inherited, prior, coupons = bound
    parent_plan, profiles, strip, radius, registered_band_width = inherited
    bands = support(coupons)
    low, high = bands["rate_interval_mm_per_cycle"]
    energy, b0, b1 = bands["max_single_band"]
    need(b1-b0 == registered_band_width, "retained single-energy width")
    rate_span = high-low
    allowance = Q(plan["reading_allowance_per_frame_mm"])
    result = []
    for row in prior["intervals"]:
        name = row["specimen"]
        a, b = row["cycles"]
        elapsed = b-a
        frames = dict(zip(parent_plan["checkpoints"][name], profiles[name], strict=True))
        early, late = frames[a], frames[b]
        fit = row["nominal"]
        m, w = Q(fit["slope"]), Q(fit["width_mm"])
        values = [d-m*y for y,d in difference(early, late, strip, (Q(0), Q(0)))]
        bottom, top = min(values), max(values)
        need(top-bottom == w, "attaining affine profile")
        intercept = (bottom+top-elapsed*(low+high))/2
        error = minimum_error(w, elapsed, rate_span)
        record = {"specimen": name, "cycles": [a,b], "nominal_affine_width_mm": w,
                  "minimum_nominal_reading_allowance_mm": error,
                  "nominal_clipping_witness": {"tilt_mm_per_mm": m, "intercept_mm": intercept,
                                              "unclipped_extrema_mm": (bottom-intercept,top-intercept)},
                  "constant_energy_width_control_J_m2": energy if w <= elapsed*(b1-b0) else None}
        if name == parent_plan["target"] and row["independent_shift"]["unresolved_leaves"] == 0:
            options = tuple(map(Q, fit["triangle_mm"]))
            adjusted = rate_span + 4*allowance/elapsed
            cover = robust_cover(early, late, strip, radius, elapsed*adjusted,
                                 plan["maximum_shift_rectangle_depth"], options)
            lower = min(leaf["lower_width_mm"] for leaf in cover)
            record["with_independent_shifts"] = {
                "lower_width_mm": lower, "nominal_upper_width_mm": w,
                "minimum_extra_rate_mm_per_cycle": max(Q(0), (lower/elapsed-adjusted)/2),
                "minimum_reading_allowance_lower_mm": minimum_error(lower, elapsed, rate_span),
                "unresolved_leaves": sum(leaf["lower_width_mm"] <= adjusted*elapsed for leaf in cover),
                "cover": cover
            }
        result.append(record)
    return marker | {"coupon_support": bands, "intervals": result}


def admit(freeze, pin):
    need(pin == digest(FREEZE) and read(FREEZE) == freeze, "externally pinned study")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT/"study.json"
    need(digest(path) == pin and read(OUT/"first-attempt.json") == marker, "externally pinned first capture")
    return read(path)


def main():
    opts = arguments(True)
    bound, freeze = bind()
    if opts.action == "seal":
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, opts.freeze_sha256)
    if opts.action == "capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json", marker)
        claim(OUT/"study.json", execute(bound, marker))
    else:
        saved = recorded(marker, opts.study_sha256)
        need(encode(saved) == encode(execute(bound, marker)), "byte-identical spatial-energy replay")
    print(digest(OUT/"study.json"))


if __name__ == "__main__":
    main()
