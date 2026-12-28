"""Independently integrate adjacent changes and verify bound attainment."""

import argparse
from fractions import Fraction as Q
from functools import cache
from itertools import combinations, pairwise, product

from run_joint import CURVATURE, admit, bind, encode, need, recorded
from audit_affine import SOURCE_AUDIT, verify_witness


def interpolate_root(a, middle, b):
    """Stationary fraction in a quadratic through fractions 0, 1/2, 1."""
    curvature = 2 * (a + b - 2 * middle)
    return (a + curvature - b) / (2 * curvature) if curvature else None


class RawFront:
    def __init__(self, coordinates, edges, radius):
        transverse, axial = coordinates
        self.value = cache(SOURCE_AUDIT.exact_contrast(transverse, axial, edges))
        self.knots = sorted({-radius, radius, *(y - x for y in transverse for x in edges if -radius < y - x < radius)})
        stationary = set()
        for a, b in pairwise(self.knots):
            left, middle, right = self.value(a), self.value((a + b) / 2), self.value(b)
            root = interpolate_root(left, middle, right)
            if root is not None and 0 <= root <= 1:
                stationary.add(a + root * (b - a))
            elif root is None and left == right:
                stationary.update((a, b))
        self.stationary = sorted(stationary)


def feasible(s, w, radius, cap):
    return -radius <= s and 0 <= w <= cap and s + w <= radius


def boundary_segments(radius, cap):
    lines = [(1, 0, -radius), (0, 1, Q(0)), (0, 1, cap), (1, 1, radius)]
    vertices = set()
    for (p, q, r), (x, y, z) in combinations(lines, 2):
        det = p * y - q * x
        if det:
            s, w = (r * y - q * z) / det, (p * z - r * x) / det
            if feasible(s, w, radius, cap):
                vertices.add((s, w))
    segments = set()
    for x, y, z in lines:
        edge = sorted((s, w) for s, w in vertices if x * s + y * w == z)
        if len(edge) >= 2:
            segments.add((edge[0], edge[-1]))
    return sorted(segments)


def literal_change(fronts, timing, s, w):
    first, second = (f.value(s + t * w) for f, t in zip(fronts, timing, strict=True))
    return second - first


def independent_range(fronts, timing, radius, cap):
    values = []
    for (s0, w0), (s1, w1) in boundary_segments(radius, cap):
        cuts = {Q(0), Q(1)}
        for f, t in zip(fronts, timing, strict=True):
            x, y = s0 + t * w0, s1 + t * w1
            cuts.update((q - x) / (y - x) for q in f.knots if min(x, y) < q < max(x, y))

        def edge(u):
            return literal_change(fronts, timing, s0 + u * (s1 - s0), w0 + u * (w1 - w0))

        grid = sorted(cuts)
        samples = [edge(x) for x in grid]
        values.extend(samples)
        for (left, right), (a, b) in zip(pairwise(grid), pairwise(samples), strict=True):
            root = interpolate_root(a, edge((left + right) / 2), b)
            if root is not None and 0 < root < 1:
                values.append(edge(left + root * (right - left)))
    if cap:
        for x, y in product(*(f.stationary for f in fronts)):
            w = (y - x) / (timing[1] - timing[0])
            s = x - timing[0] * w
            if feasible(s, w, radius, cap):
                values.append(fronts[1].value(y) - fronts[0].value(x))
    return min(values), max(values)


def check_arm(card, old, fronts, timing, steps, radius, cap, coefficient, bow_cap):
    observed_pairs = card["joint_pair_extrema_mm2"]
    need(len(observed_pairs) == len(steps) and all(len(pair) == 2 for pair in observed_pairs),
         "all seven adjacent joint ranges")
    checked = []
    for observed, fs, ts in zip(observed_pairs, pairwise(fronts), pairwise(timing), strict=True):
        values = []
        for row in observed:
            value, offset, travel = map(Q, row)
            need(feasible(offset, travel, radius, cap) and literal_change(fs, ts, offset, travel) == value,
                 "attained adjacent contrast on the same path")
            values.append(value)
        need(tuple(values) == independent_range(fs, ts, radius, cap), "independent full-domain pair extrema")
        checked.append(values)
    floors = []
    for pivot in range(len(fronts)):
        required = [Q(0)]
        for i, ((a, b), span) in enumerate(zip(checked, steps, strict=True)):
            required.append((a if i < pivot else -b) / (coefficient * span))
        floors.append(max(required))
    lower, upper = map(Q, (card["lower"], card["upper"]))
    need(list(map(Q, card["pivot_floors_mm_per_100000_cycles"])) == floors
         and lower == max(min(floors), Q(old["lower"])), "global floor over every pivot")
    bound = verify_witness(card["witness"], (-radius, radius, Q(0), cap), fronts, timing, steps, coefficient, bow_cap)
    need(lower <= upper == bound <= Q(old["upper"]) and card["exact"] is (lower == upper),
         "correct enclosure and exact-attainment claim")
    return lower, upper


def audit(plan, scope, cplan, settings, geometry, shared, prior, result, pin):
    radius = Q(scope["absolute_transverse_radius_mm"])
    edges = tuple(map(Q, cplan["band_edges_mm"]))
    coefficient = (edges[-1] - edges[0]) / 4
    bow_cap = coefficient * Q(settings["absolute_bow_limit_mm"])
    scale = settings["cycle_scale"]
    name = plan["specimen"]
    _, roster = CURVATURE.source_profiles(cplan)
    dates = sorted(roster[name])
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin and
         result["specimen"] == name and result["cycles"] == dates == prior["cycles"] == shared["cycles"]
         and result["cycle_scale"] == scale and coefficient == Q(geometry["single_image_contrast_error_mm2_per_mm_bow"]),
         "archived specimen chronology and units")
    steps = [Q(b - a, scale) for a, b in pairwise(dates)]
    coordinates = [SOURCE_AUDIT.read_coordinates(roster[name][date], name == "DEM_02") for date in dates]
    fronts = [RawFront(x, edges, radius) for x in coordinates]
    observed = result["arms"]
    need(set(observed) == set(plan["arms"]), "all registered travel caps")
    brackets = {}
    for label, roles in plan["arms"].items():
        cap = Q(label)
        need(set(observed[label]) == set(roles), "all registered directions")
        brackets[label] = {}
        for direction in roles:
            distance = dates[-1] - dates[0]
            timing = [Q(dates[-1] - c if direction == "decreasing" else c - dates[0], distance) for c in dates]
            old = prior["caps"][label][direction] if cap else shared["axial_drift_given_shared_lateral_shift"]
            brackets[label][direction] = check_arm(observed[label][direction], old, fronts, timing, steps,
                                                   radius, cap, coefficient, bow_cap)
    all_bounds = [b for arms in brackets.values() for b in arms.values()]
    shared_upper = brackets["0"]["shared"][1]
    for direction in ("increasing", "decreasing"):
        need(brackets["10"][direction][0] <= brackets["2"][direction][1]
             and brackets["2"][direction][0] <= shared_upper, "nested travel support")
    return {"status": "PASS", "independent_coordinate_rows": sum(len(x) for x, _ in coordinates),
            "archived_profiles": len(fronts), "verified_pair_ranges": len(steps) * len(all_bounds),
            "verified_pivot_floors": len(fronts) * len(all_bounds), "exact_arms": sum(a == b for a, b in all_bounds),
            "brackets": brackets}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *data, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    report = audit(*data, study, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
