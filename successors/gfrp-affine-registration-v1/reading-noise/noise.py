"""Verify the first three affine exclusions under an additional reading allowance."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import study
from audit import audit_cover
from width import robust_cover

PARENT_FREEZE = "bcc59fd2a64a7b6062c3060fa005d1c9760749fb78842747b1b212efb3688906"
PARENT_STUDY = "06fc7fa457451fb405f9fd5dfc4fced2fa8b4b01ac47a802c3fd498a5833c163"
NOISE_MM = Q(1, 40)
IDENTITY = "ae05/gfrp-affine-registration/reading-noise/1.0.0"


def selected(context, saved):
    plan, profiles, _, _, coupon = context
    frames = dict(zip(plan["checkpoints"][plan["target"]], profiles[plan["target"]], strict=True))
    for row in saved["intervals"]:
        if row["specimen"] != plan["target"] or row["independent_shift"]["unresolved_leaves"]:
            continue
        first, last = row["cycles"]
        span = last-first
        yield row, frames[first], frames[last], span, coupon + 4*NOISE_MM/span


def populate(context, saved, marker):
    plan, _, strip, radius, _ = context
    results = []
    for source, early, late, span, adjusted in selected(context, saved):
        triangle = tuple(map(Q, source["nominal"]["triangle_mm"]))
        cover = robust_cover(early, late, strip, radius, span*adjusted, plan["maximum_rectangle_depth"], triangle)
        lower = min(c["lower_width_mm"] for c in cover)
        results.append({"cycles": source["cycles"], "lower_width_mm": lower,
                        "nominal_upper_width_mm": Q(source["nominal"]["width_mm"]),
                        "unresolved_leaves": sum(c["lower_width_mm"] <= span*adjusted for c in cover),
                        "minimum_extra_rate_mm_per_cycle": study.excess(lower, span, adjusted), "cover": cover})
    return marker | {"per_frame_pointwise_reading_allowance_mm": NOISE_MM, "intervals": results}


def verify(context, saved, data):
    plan, _, strip, radius, _ = context
    counts = Counter()
    study.need(Q(data["per_frame_pointwise_reading_allowance_mm"]) == NOISE_MM, "registered per-reading allowance")
    for row, (source, a, b, span, adjusted) in zip(data["intervals"], selected(context, saved), strict=True):
        study.need(row["cycles"] == source["cycles"], "same previously certified interval")
        audit_cover(row, a, b, strip, radius, plan["maximum_rectangle_depth"], adjusted, span,
                    Q(source["nominal"]["width_mm"]), counts)
        counts["intervals_tested"] += 1
        counts["intervals_excluded"] += row["unresolved_leaves"] == 0
    return {"status": "PASS", **counts}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    context, freeze = study.bind()
    parent_marker = study.admitted(freeze, PARENT_FREEZE)
    saved = study.recorded(parent_marker, PARENT_STUDY)
    seal, result = HERE/"freeze.json", HERE/"result.json"
    fixed = {"study": IDENTITY, "parent_study_sha256": PARENT_STUDY, "parent_freeze_sha256": PARENT_FREEZE,
             "files_sha256": {f: study.digest(HERE/f) for f in ("README.md", "noise.py")}}
    if args.action == "seal":
        study.claim(seal, fixed)
        print(study.digest(seal))
        return
    study.need(args.freeze_sha256 == study.digest(seal) and study.read(seal) == fixed, "fixed additional noise protocol")
    marker = {"study": IDENTITY, "freeze_sha256": args.freeze_sha256, "parent_study_sha256": PARENT_STUDY}
    if args.action == "capture":
        study.claim(HERE/"first-attempt.json", marker)
        study.claim(result, populate(context, saved, marker))
        print(study.digest(result))
    else:
        row = study.read(result)
        study.need(args.study_sha256 == study.digest(result) and all(row[k] == v for k,v in marker.items()),
                   "same reading allowance result")
        sys.stdout.buffer.write(study.encode(verify(context, saved, row) | {"result_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
