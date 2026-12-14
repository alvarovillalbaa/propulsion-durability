"""Bind the accepted demonstrator comparison and measure spatial growth."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-coupon-demonstrator-v1")
sys.path.insert(0, str(PARENT))
import run_bridge as parent
from run_bridge import claim, digest, encode, need, read

RECEIPT = OWNER / "docs/results/2026/11-27/gfrp-coupon-demonstrator-verification.json"
METHOD = ("README.md", "protocol.json", "spatial.py", "run_spatial.py", "audit_spatial.py", "tests/test_spatial.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned demonstrator receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "unchanged demonstrator evidence")
    earlier, _, _, _, files, method = parent.bind()
    marker = parent.admit(method, receipt["freeze_sha256"])
    observed_path = PARENT / "results/study.json"
    observed_pin = receipt["files_sha256"][str(observed_path.relative_to(OWNER))]
    observed = parent.recorded(marker, observed_pin)
    freeze = {
        "study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"], "parent_study_sha256": observed_pin,
        "files_sha256": {p: digest(HERE / p) for p in METHOD},
    }
    return plan, earlier, files, observed, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned spatial-growth protocol")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original spatial-growth capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned spatial-growth outcome")
    return read(path)


def outside_contrast(metrics, layout):
    a, b, c, d = layout
    outside = ((b - a) * metrics["left"]["mean"] + (d - c) * metrics["right"]["mean"]) / (b - a + d - c)
    return metrics["strip"]["mean"] - outside


def evaluate(plan, earlier, files, accepted, pin, reader, measure, verify_offsets=None):
    responses = {}
    scale = plan["coupon_width_ticks_per_mm"]
    for name, selected in files.items():
        cycles = list(selected)
        curves = [reader(p) for p in selected.values()]
        old = accepted["specimens"][name]
        need(all(c.at(Q(earlier["center_transverse_mm"])) == Q(old["fronts"][str(i)]["center_mm"])
                 and len(c.positions) == old["fronts"][str(i)]["source_rows"]
                 for i, c in zip(cycles, curves, strict=True)), "same eight profile centers and row counts")
        layout = [
            max(Q(0), *(c.positions[0] for c in curves)),
            *map(Q, earlier["reinforcement_transverse_strip_mm"]),
            min(Q(earlier["plate_width_mm"]), *(c.positions[-1] for c in curves)),
        ]
        need(layout == sorted(set(layout)), "observed support on both sides of the nominal strip")
        intervals, comparisons = [], []
        for (i, j), endpoints, precedent in zip(pairwise(cycles), pairwise(curves), old["intervals"], strict=True):
            reference = precedent["constant_drive_comparisons"]["reported"]
            need(precedent["cycles"] == [i, j], "exact parent interval")
            band = tuple(map(Q, reference["coupon_growth_mm"])) if reference else None
            growth, widths = measure(endpoints, (Q(-1), Q(1)), layout, band, scale)
            intervals.append({"cycles": [i, j], "growth_mm": growth, "coupon_band_mm": band, "coupon_width_ticks": widths,
                              "strip_minus_outer_growth_mm": outside_contrast(growth, layout)})
        for past, later, final, a, b, c in zip(cycles, cycles[1:], cycles[2:], curves, curves[1:], curves[2:]):
            fast, slow = Q(1, later - past), Q(1, final - later)
            weights = (-fast, fast + slow, -slow)
            deceleration, _ = measure((a, b, c), weights, layout, None, scale)
            thresholds = {region: max(Q(0), data["minimum"]) / (2 * (fast + slow))
                          for region, data in deceleration.items()}
            if verify_offsets:
                verify_offsets(weights, deceleration, thresholds)
            comparisons.append({"cycles": [past, later, final], "earlier_minus_later_mm_per_cycle": deceleration,
                                "minimum_per_image_axial_offset_mm": thresholds})
        responses[name] = {"region_edges_mm": layout, "intervals": intervals, "consecutive_rate_differences": comparisons}
    need(sum(i["coupon_band_mm"] is not None for s in responses.values() for i in s["intervals"]) == 3,
         "same three constant-drive comparisons")
    return {"study": plan["study"], "freeze_sha256": pin, "coupon_width_ticks_per_mm": scale, "specimens": responses}


def main():
    from spatial import measurements

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, earlier, files, accepted, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh spatial-growth study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(plan, earlier, files, accepted, args.freeze_sha256, lambda p: parent.fronts.read(p, False), measurements)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical spatial-growth replay")
    print(digest(path))


if __name__ == "__main__":
    main()
