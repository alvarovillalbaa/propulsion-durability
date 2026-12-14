"""Rebuild continuous shift-scale chord bounds from the raw profile archive."""

from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations

from run_scale import parent, require
from audit_history import archive, at


class Chords:
    def __init__(self, profiles, transitions, center):
        self.profiles = [(profiles[i], profiles[j]) for i, j in transitions]
        self.knots = [tuple(sorted(set(early[0]) | set(late[0]))) for early, late in self.profiles]
        self.center = center

    def residual(self, specimen, triple, shift, scale):
        early, late = self.profiles[specimen]
        a, b, c = triple
        mapped = [y + shift + (y - self.center) * scale for y in triple]
        first, middle, last = (at(late, u) - at(early, u) for u in mapped)
        return middle - ((c - b) * first + (b - a) * last) / (c - a)

    @lru_cache(maxsize=8192)
    def bounds(self, specimen, triple, shift, halfwidth):
        left, right = shift
        positions = self.knots[specimen]
        families = []
        samples = {(d, e) for d in shift for e in (-halfwidth, halfwidth)}
        for y in triple:
            c = y - self.center
            width = abs(c) * halfwidth
            i = bisect_left(positions, y + left - width)
            j = bisect_right(positions, y + right + width)
            rhs = tuple(knot - y for knot in positions[i:j])
            domains = [(r, max(left, r - width), min(right, r + width)) for r in rhs]
            for r, lo, hi in domains:
                require(lo <= hi, "raw line intersects the registered shift domain")
                if c:
                    samples.add((lo, (r - lo) / c))
                    samples.add((hi, (r - hi) / c))
                else:
                    samples.update(((r, -halfwidth), (r, halfwidth)))
            families.append((c, rhs, domains))
        for (c, _, domains), (other, offsets, _) in combinations(families, 2):
            for r, lo, hi in domains:
                if c:
                    p, q = sorted(d + other * (r - d) / c for d in (lo, hi))
                    a, b = bisect_left(offsets, p), bisect_right(offsets, q)
                    for w in offsets[a:b]:
                        d = (c * w - other * r) / (c - other)
                        samples.add((d, (r - d) / c))
                else:
                    width = halfwidth * abs(other)
                    a, b = bisect_left(offsets, r - width), bisect_right(offsets, r + width)
                    for w in offsets[a:b]:
                        samples.add((r, (w - r) / other))
        require(all(left <= d <= right and abs(e) <= halfwidth for d, e in samples),
                "all independent intersection vertices lie inside the cell")
        # Along each edge and knot line, the residual is linear between these points.
        vals = [self.residual(specimen, triple, d, e) for d, e in samples]
        return min(vals), max(vals)


def decode_rectangle(code, radius):
    axes = [(-radius, radius), (-radius, radius)]
    for bit in code:
        j = max(range(2), key=lambda k: axes[k][1] - axes[k][0])
        a, b = axes[j]
        mid = (a + b) / 2
        axes[j] = (a, mid) if bit == "0" else (mid, b)
    return axes


def audit(plan, old, science, frames, predecessor, saved, marker):
    source = parent.parent.first.parent.run_retiming.prior.BENCHMARK
    recovered, profiles, rows = archive(source, old)
    require(recovered == frames == saved["frames"] and all(saved[k] == v for k, v in marker.items()),
            "independently read the same processed frame roster")
    transitions = []
    for specimen in (0, 1):
        ids = [i for i, frame in enumerate(frames) if frame[0] == specimen]
        transitions.append([ids[old["phases"]["40_Nm"][1] - 1], ids[old["phases"]["60_Nm"][0]]])
    require(transitions == saved["transition_frame_indices"] == predecessor["transition_frame_indices"],
            "same pinned transition across the 40 and 60 Nm phases")
    require(set(saved["windows"]) == set(old["shape_windows_mm"]), "all archived transverse strips")
    counts = Counter()
    bounds = Chords(profiles, transitions, Q(plan["scale_anchor_mm"]))
    radius = Q(plan["shift_halfwidth_mm"])
    for window, arms in saved["windows"].items():
        require(set(arms) == set(plan["independent_scale_error_halfwidths"]), "all prescribed scale allowances")
        domain = tuple(map(Q, old["shape_windows_mm"][window]))
        original = predecessor["windows"][window][plan["shift_halfwidth_mm"]]
        leaves = original["leaves"]
        keys = sorted(leaves)
        require(keys and all(set(k) <= {"0", "1"} for k in keys)
                and all(not b.startswith(a) for a, b in zip(keys, keys[1:]))
                and sum(Q(1, 2**len(k)) for k in keys) == 1, "verified closed shift rectangle cover")
        for label, study in arms.items():
            h = Q(label)
            require(set(study["transition_cell_lower_bounds_mm"]) == set(leaves), "each closed cell has a claimed lower bound")
            proofs = []
            for code, card in leaves.items():
                triple = tuple(map(Q, card["support_ordinates_mm"]))
                a, b, c = triple
                require(domain[0] <= a < b < c <= domain[-1], "dual support belongs to the common strip")
                shifts = decode_rectangle(code, radius)
                left, right = [bounds.bounds(i, triple, d, h) for i, d in enumerate(shifts)]
                lower = max(Q(0), left[0] - right[1], right[0] - left[1]) / 2
                require(lower == Q(study["transition_cell_lower_bounds_mm"][code]),
                        "independent raw-profile cell chord bound")
                proofs.append(lower)
                counts["shift_scale_cells"] += 1
            lower = min(proofs)
            upper = Q(original["history_residual_mm_bounds"][1])
            require(Q(study["transition_lower_bound_mm"]) == lower
                    and list(map(Q, study["history_residual_mm_bounds"])) == [lower / 2, upper]
                    and Q(study["necessary_per_frame_axial_error_mm"]) == lower / 4,
                    "verified clock-independent transition, history and per-frame bounds")
            counts["scale_cases"] += 1
    return {"status": "PASS", "processed_profile_rows": rows, "counts": dict(counts)}
