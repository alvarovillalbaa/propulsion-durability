"""Compare the best affine-corrected GFRP rate width with the coupon band."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

from width import difference, one_fit, robust_cover

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("gfrp-load-transfer-v1")))
import run_transfer as previous
from run_transfer import claim, digest, encode, need, read

RECEIPT = OWNER / "docs/results/2026/11-28/gfrp-load-transfer-verification.json"
FILES = ("README.md", "protocol.json", "width.py", "study.py", "audit.py", "tests/test_width.py")
OUT = HERE / "results"
FREEZE = HERE / "freeze.json"


def bind():
    plan = read(HERE/"protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned five-coupon and full-front receipt")
    receipt = read(RECEIPT)
    need(all(digest(OWNER/f) == pin for f, pin in receipt["files_sha256"].items()), "unchanged first-capture evidence")
    relative = previous.HERE.relative_to(OWNER).as_posix()
    pins = receipt["files_sha256"]
    context, method = previous.bind()
    captured = previous.recorded(previous.admit(method, pins[f"{relative}/freeze.json"]),
                                pins[f"{relative}/results/study.json"])
    earlier_plan, earlier_inputs, _, sources, reader = context
    target = plan["target"]
    need(plan["checkpoints"][target] == earlier_plan["target_pre_edge_cycles"] and
         all(tuple(plan["checkpoints"][k]) == v for k, v in previous.ROSTER.items()),
         "same five target and five reference images")
    bridge = earlier_inputs[1][1]
    strip = tuple(map(Q, plan["strip_mm"]))
    radius = Q(plan["independent_transverse_radius_mm"])
    need(tuple(bridge["reinforcement_transverse_strip_mm"]) == strip and radius >= 0, "same physical strip")
    band = captured["geometry_cases"]["0"][previous.COMMON]["arms"]["all"]
    coupon_width = Q(band["coupon_width_mm_per_cycle"])
    profiles = {specimen: tuple(reader.read(sources[specimen][c], specimen == target) for c in cycles)
                for specimen, cycles in plan["checkpoints"].items()}
    need(all(curve.positions[0] <= strip[0]-radius < strip[1]+radius <= curve.positions[-1]
             for group in profiles.values() for curve in group), "measured support for the entire shifted strip")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "files_sha256": {f: digest(HERE/f) for f in FILES}}
    return (plan, profiles, strip, radius, coupon_width), freeze


def excess(width, span, coupon):
    return max(Q(0), (width/span - coupon)/2)


def execute(inputs, marker):
    plan, profiles, strip, radius, coupon = inputs
    rows = []
    for specimen, group in profiles.items():
        for (c0, c1), (early, late) in zip(pairwise(plan["checkpoints"][specimen]), pairwise(group), strict=True):
            span = c1 - c0
            points = difference(early, late, strip, (Q(0), Q(0)))
            fit = one_fit(points)
            observed = [g for _, g in points]
            record = {"specimen": specimen, "cycles": (c0, c1), "merged_knots": len(points),
                      "uncorrected_width_mm": max(observed)-min(observed), "nominal": fit,
                      "nominal_minimum_extra_rate_mm_per_cycle": excess(fit["width_mm"], span, coupon)}
            if specimen == plan["target"]:
                threshold = span*coupon
                cover = robust_cover(early, late, strip, radius, threshold,
                                     plan["maximum_rectangle_depth"], fit["triangle_mm"])
                lower = min(c["lower_width_mm"] for c in cover)
                record["independent_shift"] = {"lower_width_mm": lower, "nominal_upper_width_mm": fit["width_mm"],
                                               "minimum_extra_rate_mm_per_cycle": excess(lower, span, coupon),
                                               "unresolved_leaves": sum(c["lower_width_mm"] <= threshold for c in cover),
                                               "cover": cover}
            rows.append(record)
    return marker | {"coupon_width_mm_per_cycle": coupon, "intervals": rows}


def admitted(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT/"study.json"
    need(digest(path) == pin and read(OUT/"first-attempt.json") == marker, "pinned first capture")
    return read(path)


def arguments(actions):
    cli = argparse.ArgumentParser(description=__doc__)
    if actions:
        cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    return cli.parse_args()


def main():
    args = arguments(True)
    inputs, freeze = bind()
    if args.action == "seal":
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admitted(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json", marker)
        claim(OUT/"study.json", execute(inputs, marker))
    else:
        need(encode(recorded(marker, args.study_sha256)) == encode(execute(inputs, marker)),
             "byte-identical analysis replay")
    print(digest(OUT/"study.json"))


if __name__ == "__main__":
    main()
