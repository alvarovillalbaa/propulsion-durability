"""Independent spatial integration and history threshold reconstruction."""

import argparse
from bisect import bisect_left
import csv
from fractions import Fraction as Q
from itertools import combinations, pairwise
import json

from run import HERE, need, read, replay_input, source_profiles


def read_coordinates(path, header):
    with path.open(encoding="ascii", newline="") as file:
        rows = csv.reader(file)
        if header:
            need(next(rows) == ["Crack Extension [mm]", "Y-coordinate [mm]"], "published columns")
        positions, extensions = zip(*((Q(y), Q(x)) for x, y in rows))
    need(all(b > a for a, b in pairwise(positions)), "strict source coordinates")
    return positions, extensions


def exact_contrast(positions, heights, edges):
    prefix = [Q(0)]
    for (a, b), (h0, h1) in zip(pairwise(positions), pairwise(heights), strict=True):
        prefix.append(prefix[-1] + (b-a)*(h0+h1)/2)

    def integral_at(y):
        i = bisect_left(positions, y)
        if positions[i] == y:
            return prefix[i]
        left = positions[i-1]
        s = y-left
        rate = (heights[i]-heights[i-1])/(positions[i]-left)
        return prefix[i-1] + s*heights[i-1] + rate*s*s/2

    def at(shift):
        a, b, c, d = [integral_at(x+shift) for x in edges]
        return (d-c)+(b-a)-(c-b)

    return at


def extrema_from_midpoints(contrast, positions, edges, radius):
    knots = sorted({-radius, radius, *(y-edge for y in positions for edge in edges if -radius < y-edge < radius)})
    grid = [(s, contrast(s)) for s in knots]
    values = [v for _, v in grid]
    for (left, f0), (right, f1) in pairwise(grid):
        middle = contrast((left+right)/2)
        quad = 2*(f0+f1-2*middle)
        linear = f1-f0-quad
        if quad:
            x = -linear/(2*quad)
            if 0 < x < 1:
                values.append(f0 + linear*x + quad*x*x)
    return min(values), max(values)


def domain_kernel(edges):
    width = edges[-1]-edges[0]
    origins = [x-(edges[0]+edges[-1])/2 for x in edges]
    signs = [1, -1, 1]
    moment = [sum(s*(b**j-a**j)/j for s, (a,b) in zip(signs, pairwise(origins), strict=True))
              for j in (1, 2, 3)]
    need(moment[:2] == [0, 0] and moment[2]/2 == width**3/32, "balanced band moments")
    half = width/2
    # Independently integrate the two centered kernel pieces via exact Simpson.
    inner = lambda t: (half-t)**2/2 - (half/2-t)**2
    outer = lambda t: (half-t)**2/2
    integral = width/12*(inner(0)+4*inner(half/4)+inner(half/2)+
                         outer(half/2)+4*outer(3*half/4)+outer(half))
    need(integral == moment[2]/2 and inner(half/2) == outer(half/2), "kernel area and continuity")
    return integral


def check_history(cycles, ranges, functions, name, result, span, coefficient, radius):
    count = len(cycles)
    turn = name == "no_outer_then_center"
    needed_pivots = cycles if turn else [None]
    need([row["pivot_cycle"] for row in result["trials"]] == needed_pivots, "all registered history branches")

    def walks(pivot):
        if name == "no_center_dominance":
            return [cycles]
        if name == "no_outer_dominance":
            return [cycles[::-1]]
        index = cycles.index(pivot)
        return [cycles[:index+1][::-1], cycles[index:]]

    thresholds = []
    for candidate in result["trials"]:
        walks_here = walks(candidate["pivot_cycle"])
        propagated = {}
        violations = []
        for walk in walks_here:
            lower = ranges[walk[0]][0]
            for cycle in walk:
                L, U = ranges[cycle]
                lower = max(lower, L)
                propagated[cycle] = lower
                violations.append(lower-U)
        breach = max(Q(0), *violations)
        need(Q(candidate["bow_mm"]) == breach/(span/2), "independent minimum uniform widening")
        if breach:
            first, second = candidate["conflict_cycles"]
            need(any(first in arm and second in arm and arm.index(first) < arm.index(second) for arm in walks_here) and
                 ranges[first][0] - ranges[second][1] == breach, "bound-attaining conflicting checkpoint order")
        else:
            need(candidate["conflict_cycles"] is None, "zero widening has no positive conflict")
        thresholds.append((candidate, propagated))

    chosen, propagated = min(thresholds, key=lambda item: Q(item[0]["bow_mm"]))
    need(result["selected"] == chosen, "minimum bow and earliest pivot")
    radius_error = Q(chosen["bow_mm"])*span/4
    target = {}
    for row, cycle in zip(result["witness"], cycles, strict=True):
        need(row["cycle"] == cycle, "complete correction witness")
        wanted = Q(row["corrected_contrast_mm2"])
        uncorrected = Q(row["uncorrected_target_mm2"])
        L, U = ranges[cycle]
        need(wanted == propagated[cycle]-radius_error and L-radius_error <= wanted <= U+radius_error,
             "smallest feasible corrected contrast")
        need(uncorrected == min(U, max(L, wanted)), "witness contrast projection")
        a, b = map(Q, row["shift_bracket_mm"])
        need(-radius <= a <= b <= radius and
             (functions[cycle](a)-uncorrected)*(functions[cycle](b)-uncorrected) <= 0, "attainable contrast bracket")
        k = Q(row["axial_second_derivative_per_mm"])
        need(abs(k)*span**2/8 <= Q(chosen["bow_mm"]) and wanted == uncorrected+k*coefficient,
             "explicit constant curvature witness")
        target[cycle] = wanted
    for arm in walks(chosen["pivot_cycle"]):
        need(all(target[a] <= target[b] for a,b in pairwise(arm)), "corrected history order")
    return len(thresholds), count


def audit(plan, result, pin):
    _, roster = source_profiles(plan)
    edges = list(map(Q, plan["band_edges_mm"]))
    span = edges[-1]-edges[0]
    coefficient = domain_kernel(edges)
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin and
         set(result["specimens"]) == set(roster), "result identity")
    need(Q(result["interior_span_mm"]) == span and Q(result["curvature_kernel_integral_mm3"]) == coefficient and
         Q(result["single_image_contrast_error_mm2_per_mm_bow"]) == coefficient*8/span**2, "curvature scale")
    radii = {tag: Q(radius) for tag, radius in plan["shift_radii_mm"].items()}
    budgets = list(map(Q, plan["illustrative_bow_budgets_mm"]))
    n_files = count = pair_count = branches = witnesses = 0
    for specimen, observations in sorted(roster.items()):
        cycles = sorted(observations)
        curves = {}
        functions = {}
        for cycle in cycles:
            x, h = read_coordinates(observations[cycle], specimen == "DEM_02")
            curves[cycle] = x
            functions[cycle] = exact_contrast(x, h, edges)
            n_files += 1
            count += len(x)
        for tag, radius in radii.items():
            part = result["specimens"][specimen][tag]
            ranges = {cycle: extrema_from_midpoints(functions[cycle], curves[cycle], edges, radius) for cycle in cycles}
            for cycle, row in zip(cycles, part["checkpoints"], strict=True):
                need(row["cycle"] == cycle, "audited checkpoint")
                for index, key in enumerate(("minimum", "maximum")):
                    value, shift = map(Q, row[key])
                    need(-radius <= shift <= radius and value == ranges[cycle][index] == functions[cycle](shift),
                         "independent exact shift endpoint")
            expected_pairs = [(a, b, j == i+1) for (i, a), (j, b) in combinations(enumerate(cycles), 2)]
            for row, (a, b, adjacent) in zip(part["pairs"], expected_pairs, strict=True):
                need(row["cycles"] == [a, b] and row["adjacent"] is adjacent, "complete pair roster")
                lo = ranges[b][0]-ranges[a][1]
                hi = ranges[b][1]-ranges[a][0]
                need(Q(row["erase_strict_sign_at_bow_mm"]) == max(Q(0), lo, -hi)/(span/2), "pair sign threshold")
                for bow in budgets:
                    expected = [lo - 2*bow*coefficient*8/span**2, hi + 2*bow*coefficient*8/span**2]
                    band = row["budgets"][str(bow)]
                    need(list(map(Q, band["interval_mm2"])) == expected, "same-sign uncertainty sum")
                    need(band["sign"] == ("outer" if expected[0] > 0 else "center" if expected[1] < 0 else "unresolved"),
                         "strict pair sign")
                    pair_count += 1
            for key in plan["history_models"]:
                b, w = check_history(cycles, ranges, functions, key, part["history_models"][key], span, coefficient, radius)
                branches += b
                witnesses += w

    need(count == result["coordinate_rows"] == plan["expected_coordinate_rows"], "all source coordinate rows")
    return {"source_profiles": n_files, "coordinate_rows": count, "exact_pair_budget_checks": pair_count,
            "exact_history_branch_checks": branches, "winning_history_image_witnesses": witnesses}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    result = replay_input(plan, args.freeze_sha256, args.study_sha256)
    print(json.dumps(audit(plan, result, args.freeze_sha256), sort_keys=True))
