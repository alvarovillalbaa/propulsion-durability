"""Bound the joint-coordinate differences of the archived GFRP front maps."""

import argparse
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("gfrp-front-projection-v1")
FREEZE = HERE / "freeze.json"
RESULT = HERE / "results/study.json"
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-front-projection-initial-verification.json"

sys.path.insert(0, str(PREVIOUS))
from run_front import claim, digest, encode, need, read


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    need(digest(RECEIPT) == plan["initial_receipt_sha256"] and receipt["byte_identical_replay"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "accepted initial front study")
    sources = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): plan["initial_receipt_sha256"]}
    for path, pin in sources.items():
        src = OWNER / path
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == pin, "confined exact input")
    method = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {n: digest(HERE/n) for n in ("README.md", "protocol.json", "run_front.py", "audit_joint.py")}}
    fiducial = OWNER / "successors/gfrp-fiducial-transfer-v1"
    initial = read(PREVIOUS / "results/study.json")
    need(initial["freeze_sha256"] == receipt["freeze_sha256"]
         and digest(PREVIOUS / "results/study.json") == receipt["study_sha256"], "initial freeze and study")
    return (read(PREVIOUS / "protocol.json"), initial, read(fiducial / "protocol.json"),
            read(fiducial / "results/study.json"), read(OWNER / "successors/gfrp-width-scale-v1/results/study.json"), method)


def linear_terms(matrix, x, y):
    _, _, _, a, b, c, g, h = matrix
    return (a*x + b*y + c, a, b), (1 + g*x + h*y, g, h)


def multiply(left, right):
    a, b, c = left
    d, e, f = right
    return a*d, a*e + b*d, a*f + c*d, b*e, b*f + c*e, c*f


def enclose_pair(left, right, radius):
    ni, di = left
    nj, dj = right
    base, x, y, xx, xy, yy = [a-b for a,b in zip(multiply(ni, dj), multiply(nj, di), strict=True)]
    rx = radius*(abs(x) + abs(y)) + radius**2*abs(xy)
    low = base - rx + radius**2*(min(0, xx) + min(0, yy))
    high = base + rx + radius**2*(max(0, xx) + max(0, yy))
    di_r = radius*(abs(di[1]) + abs(di[2]))
    dj_r = radius*(abs(dj[1]) + abs(dj[2]))
    need(di[0] > di_r and dj[0] > dj_r, "positive projective denominators")
    d_low, d_high = (di[0]-di_r)*(dj[0]-dj_r), (di[0]+di_r)*(dj[0]+dj_r)
    bounds = low/d_low, low/d_high, high/d_low, high/d_high
    return min(bounds), max(bounds)


def max_absolute(intervals):
    return [max(max(0, lo, -hi) for lo, hi in intervals), max(max(abs(lo), abs(hi)) for lo, hi in intervals)]


def build(plan, initial, fid_plan, fid, width, marker):
    frames = {}
    for label, frame in initial["frames"].items():
        need(frame["status"] == "transfer_evaluated", "resolved archived correspondence")
        maps = [list(map(Q, case["projective"]["maps"][1]))
                for fold in fid["cases"][label]["cases"].values() for case in fold.values()]
        origin = fid_plan["frames"][f"{label}-late"]["crop_xyxy"][:2]
        scale = fid_plan["input_normalization_px"]
        radius = Q(plan["raw_sensitivity_radius_px"], scale)
        pairs = {}
        for t, row in frame["sampled_rows"].items():
            x, y = [(Q(v)-o)/scale for v, o in zip(row["raw_estimate_xy"], origin, strict=True)]
            pairs[t] = [enclose_pair(left, right, radius)
                        for left, right in combinations([linear_terms(m, x, y) for m in maps], 2)]
        anchor = str(plan["anchor_mm"])
        rows = {}
        for t, intervals in pairs.items():
            aligned = [(lo-b, hi-a) for (lo, hi), (a, b) in zip(intervals, pairs[anchor], strict=True)]
            rows[t] = {"axial": max_absolute(intervals), "aligned": [0, 0] if t == anchor else max_absolute(aligned)}
        pitch = list(map(Q, width["specimens"][label]["full_pitch_range_mm"]))
        maxima = {}
        for key in ("axial", "aligned"):
            locations = [max(rows, key=lambda t: rows[t][key][i]) for i in range(2)]
            maxima[key] = {"interval_mm": [rows[t][key][i]*pitch[i] for i,t in enumerate(locations)],
                           "bound_locations_mm": list(map(int, locations))}
        frames[label] = {"pair_count": len(pairs[anchor]), "sampled_rows_in_squares": rows,
                         "maxima": maxima, "front_threshold_mm": Q(frame["front_threshold_mm"])}
    return marker | {"frames": frames}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not RESULT.parent.exists(), "fresh front projection study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned front projection method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(first, marker)
        claim(RESULT, build(*inputs, marker))
        print(digest(RESULT))
        return
    need(read(first) == marker and digest(RESULT) == args.study_sha256, "pinned front projection outcome")
    if args.action == "replay":
        need(encode(build(*inputs, marker)) == RESULT.read_bytes(), "byte-identical front projection replay")
        print(digest(RESULT))
    else:
        from audit_joint import audit
        sys.stdout.buffer.write(encode(audit(*inputs, read(RESULT), marker) | {"study_sha256": digest(RESULT)}))


if __name__ == "__main__":
    main()
