"""Extend exact transition chord bounds to transverse shift and scale error."""

import argparse
from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-front-transverse-stability-v1")
RECEIPT = OWNER / "docs/results/2026/12-04/gfrp-front-transverse-stability-verification.json"
FREEZE = HERE / "freeze.json"
RESULT = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_transverse as parent
from run_transverse import admit, claim, difference, digest, encoded, load, read, require


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["shift_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["byte_identical_replay"] and receipt["gitless"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "certified transverse origin baseline")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, want in paths.items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == want,
                "confined verified processed fronts and covers")
    old_plan, _, science_plan, science, frames, _, previous = parent.bind()
    require(load(parent.FREEZE) == previous and digest(parent.FREEZE) == receipt["freeze_sha256"]
            and digest(parent.RESULT) == receipt["study_sha256"]
            and plan["shift_halfwidth_mm"] in old_plan["transverse_shift_halfwidths_mm"], "same audited shift cover")
    names = ("README.md", "protocol.json", "run_scale.py", "audit_scale.py")
    method = {"study": plan["study"], "source_sha256": paths, "files_sha256": {p: digest(HERE / p) for p in names}}
    return plan, science_plan, science, frames, load(parent.RESULT), method


def shift_cell(code, radius):
    box = [(-radius, radius), (-radius, radius)]
    for i, bit in enumerate(code):
        j = i % 2
        a, b = box[j]
        center = (a + b) / 2
        box[j] = (a, center) if bit == "0" else (center, b)
    return tuple(box)


def vertices(curve, ys, center, shifts, cap):
    a, b = shifts
    result = set(product((a, b), (-cap, cap)))
    families = []
    for y in ys:
        c = y - center
        spread = abs(c) * cap
        left, right = bisect_left(curve.positions, y + a - spread), bisect_right(curve.positions, y + b + spread)
        offsets = [k - y for k in curve.positions[left:right]]
        lines = []
        for r in offsets:
            if c:
                lo, hi = sorted(((r - a) / c, (r - b) / c))
                lo, hi = max(lo, -cap), min(hi, cap)
            else:
                lo, hi = -cap, cap
            require(lo <= hi, "knot line crosses the box")
            result.update(((r - c * lo, lo), (r - c * hi, hi)))
            lines.append((r, lo, hi))
        families.append((c, offsets, lines))
    for (p, _, lines), (q, offsets, _) in combinations(families, 2):
        difference = q - p
        for r, lo, hi in lines:
            first = bisect_left(offsets, r + difference * lo)
            last = bisect_right(offsets, r + difference * hi)
            for other in offsets[first:last]:
                e = (other - r) / difference
                result.add((r - p * e, e))
    return result


def envelope(curve, ys, center, shifts, cap):
    a, b, c = ys
    w = (b - a) / (c - a)
    values = []
    for shift, scale in vertices(curve, ys, center, shifts, cap):
        f, g, h = (curve.at(y + shift + scale * (y - center)) for y in ys)
        values.append(g - (1 - w) * f - w * h)
    return min(values), max(values)


def build(plan, old, science, frames, predecessor, marker):
    catalogue = admit(science)
    profiles = [read(catalogue[old["specimens"][spec]][cycle], False) for spec, cycle, _ in frames]
    transitions = predecessor["transition_frame_indices"]
    shift_text = plan["shift_halfwidth_mm"]
    radius = Q(shift_text)
    center = Q(plan["scale_anchor_mm"])
    max_scale = max(map(Q, plan["independent_scale_error_halfwidths"]))
    windows = {}
    for window, bounds in old["shape_windows_mm"].items():
        a, b = map(Q, bounds)
        padding = radius + max(abs(a - center), abs(b - center)) * max_scale
        changes = [difference(profiles[i], profiles[j], a - padding, b + padding) for i, j in transitions]
        inherited = predecessor["windows"][window][shift_text]
        history_upper = Q(inherited["history_residual_mm_bounds"][1])
        cells = [(code, shift_cell(code, radius), tuple(map(Q, row["support_ordinates_mm"])))
                 for code, row in inherited["leaves"].items()]
        trials = {}
        for label in plan["independent_scale_error_halfwidths"]:
            scale = Q(label)

            @lru_cache(maxsize=4096)
            def at_box(i, box, triple):
                return envelope(changes[i], triple, center, box, scale)

            bounds_by_cell = {}
            for code, box, triple in cells:
                x, y = at_box(0, box[0], triple)
                u, v = at_box(1, box[1], triple)
                lower = max(Q(0), x - v, u - y) / 2
                if not scale:
                    require(lower == Q(inherited["leaves"][code]["lower_mm"]), "exact inherited scale-zero cell")
                bounds_by_cell[code] = lower
            lower = min(bounds_by_cell.values())
            require(lower / 2 <= history_upper, "ordered sensitivity bounds")
            trials[label] = {"transition_cell_lower_bounds_mm": bounds_by_cell, "transition_lower_bound_mm": lower,
                             "history_residual_mm_bounds": [lower / 2, history_upper],
                             "necessary_per_frame_axial_error_mm": lower / 4}
        windows[window] = trials
    return marker | {"frames": frames, "transition_frame_indices": transitions, "windows": windows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not RESULT.parent.exists(), "fresh transverse scale study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned transverse scale method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(first, marker)
        claim(RESULT, build(*inputs, marker))
        print(digest(RESULT))
        return
    require(load(first) == marker and digest(RESULT) == args.study_sha256, "pinned transverse scale outcome")
    if args.action == "replay":
        require(encoded(build(*inputs, marker)) == RESULT.read_bytes(), "byte-identical transverse scale replay")
        print(args.study_sha256)
    else:
        from audit_scale import audit
        sys.stdout.buffer.write(encoded(audit(*inputs, load(RESULT), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
