"""Verify a finer stationary spline search after the frozen first capture."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parents[1] / "successors/gfrp-stationary-warp-v1"
sys.path.insert(0, str(STUDY))

from run_stationary_warp import Candidate, bind, digest, encode, lattice, lp_kernel, need, optimize, read
from audit_stationary_warp import verify_dual, verify_upper
from check_stationary_warp_kernel import compute

SPACING = "5/4"
CAPS = ("1/10", "1/4")
TEMPLATE = "reference_span_times_three"


def refine(study_pin):
    path = STUDY / "results/study.json"
    need(digest(path) == study_pin, "pinned first stationary warp study")
    plan, frame, _, span, method = bind()
    value = read(path)
    need(value["freeze_sha256"] == digest(STUDY / "freeze.json") and read(STUDY / "freeze.json") == method,
         "same frozen inputs")
    registered = {**plan, "spline_spacing_mm": SPACING}
    data = lattice(registered, frame, span)
    shifts = data[-1][TEMPLATE]
    saved = next(x for x in value["templates"] if x["template"] == TEMPLATE)
    need(list(map(Q, saved["shifts_mm"])) == shifts, "same promising shift template")
    kernels = lp_kernel()
    slopes = [max(abs(f.at(b)-f.at(a))/(b-a) for a, b in pairwise(f.positions)) for f in data[0]]
    records = []
    for cap in map(Q, CAPS):
        result = optimize(registered, Candidate(data, shifts, cap), kernels)
        status = result["status"]
        counts = {}
        if status == "attained":
            counts["independent_cubic_pieces"] = verify_upper(registered, data, shifts, result, cap)
        elif status == "excluded_spline_family":
            counts["independent_dual_terms"] = verify_dual(data, shifts, result, cap)
            counts["arbitrary_warp"] = compute(data, shifts, result, cap, slopes)
        records.append({"cap_per_mm2": cap, **result, **counts})
        print(f"Finer stationary spline, cap {float(cap)}: {status}", file=sys.stderr, flush=True)
        if status == "attained":
            break
    return {"status": "PASS", "phase": "post_capture_spline_refinement", "study_sha256": study_pin,
            "spacing_mm": Q(SPACING), "template": TEMPLATE, "shifts_mm": shifts,
            "knots_mm": data[-2], "cases": records}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--study-sha256", required=True)
    print(encode(refine(cli.parse_args().study_sha256)).decode(), end="")
