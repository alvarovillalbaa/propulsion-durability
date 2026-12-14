"""Verify the quadratic-annihilating supports and continuous witnesses."""

from fractions import Fraction as Q
from itertools import combinations, pairwise
from math import prod

from audit_relative import audit_cover_piece, probe_roster
from run_relative import need, previous


def parse_support(raw, nodes):
    support = [tuple(map(Q, term)) for term in raw]
    points = [x for x, _ in support]
    need(len(points) == 4 and len(set(points)) == 4 and set(points) <= set(nodes),
         "four distinct registered support positions")
    need(all(sum(w*x**power for x, w in support) == 0 for power in range(3))
         and sum(w for _, w in support if w > 0) == 1, "unit positive mass and three zero moments")
    return support


def grid_width(frames, nodes, shift, support=None):
    a, b = frames
    gap = {x: b.at(x+shift)-a.at(x) for x in nodes}
    largest = Q(0)
    for points in combinations(nodes, 4):
        scale = [1/prod(x-y for y in points if y != x) for x in points]
        mass = sum(abs(w) for w in scale)/2
        largest = max(largest, abs(sum(w*gap[x] for w, x in zip(scale, points, strict=True)))/mass)
    if support is not None:
        need(sum(w*gap[x] for x, w in support) == largest, "declared support attains the finite-grid width")
    return largest


def audit_projection(plan, frames, core, radius, projection):
    nodes = list(map(Q, projection["nodes_mm"]))
    mesh_count = plan["fixed_strip_segments"]
    need(tuple(map(Q, projection["core_mm"])) == core and len(nodes) == mesh_count+1
         and nodes[0] == core[0] < core[1] == nodes[-1]
         and all((b-a)*mesh_count == core[1]-core[0] for a, b in pairwise(nodes)), "registered fixed-strip mesh")
    anchor = parse_support(projection["nominal_support"], nodes)
    nominal = grid_width(frames, nodes, 0, anchor)
    pieces, cursor = 0, -2*radius
    spans = {}
    for leaf in projection["leaves"]:
        a, b = map(Q, leaf["shift_mm"])
        bound = Q(leaf["contrast_minimum_mm"])
        support = parse_support(leaf["support"], nodes)
        need(a == cursor < b <= 2*radius, "complete relative shift cover without overlaps")
        pieces += audit_cover_piece(frames, (anchor, support), a, b, bound)
        spans[a, b] = bound
        cursor = b
    budget = plan["maximum_relative_shift_splits"]
    mids, splits = probe_roster(spans, radius, budget)
    shift = Q(projection["best_relative_shift_mm"])
    need(cursor == 2*radius and str(shift) in mids and splits == projection["splits"]
         and len(spans) == splits+1, "registered dyadic subdivision budget")
    lower = max(Q(0), min(spans.values()))
    upper = grid_width(frames, nodes, shift)
    need(nominal == Q(projection["nominal_grid_width_mm"])
         and 0 <= lower <= upper <= nominal
         and [lower, upper] == list(map(Q, projection["minimum_grid_width_mm"]))
         and (upper-lower <= Q(plan["fixed_strip_width_tolerance_mm"]) or splits == budget),
         "finite-grid enclosure and stopping rule")
    return lower, shift, pieces


def continuous_range(frames, strip, shifts, beta, slope):
    early, late = frames
    first, last = strip
    sa, sb = shifts
    center = (first+last)/2
    knots = set(strip)
    for frame, shift in zip(frames, shifts, strict=True):
        knots.update(x-shift for x in frame.positions if first < x-shift < last)
    ordered = sorted(knots)
    extrema = []
    stationary_count = 0
    for lo, hi in pairwise(ordered):
        f0 = late.at(lo+sb)-early.at(lo+sa)
        f1 = late.at(hi+sb)-early.at(hi+sa)
        grad = (f1-f0)/(hi-lo)-slope
        candidates = [lo, hi]
        if beta:
            p = center+grad/(2*beta)
            if lo < p < hi:
                candidates.append(p)
                stationary_count += 1
        extrema.extend(f0 + (x-lo)*(grad+slope) - slope*x - beta*(x-center)**2 for x in candidates)
    return (min(extrema), max(extrema)), len(ordered), stationary_count


def audit(plan, parent_plan, context, affine, old, study, marker):
    inputs, _, _ = context
    cfg, data, _, rate_width = inputs
    cycles = parent_plan["decisive_pair_cycles"]
    strip, radius = data[2:4]
    core = strip[0]+radius, strip[1]-radius
    delta = (cycles[1]-cycles[0])*rate_width+4*Q(cfg["reading_allowance_mm"])
    need(all(study[k] == v for k, v in marker.items())
         and delta == Q(study["allowed_width_mm"]) == Q(old["allowed_width_mm"]) > 0,
         "same measured pair, coupon band and observation allowance")
    frames = previous.source_frames(data, parent_plan["specimen"], cycles)
    grid_lower, d, pieces = audit_projection(plan, frames, core, radius, study["projection"])
    scale_lower = 1-delta/grid_lower if grid_lower > delta else Q(0)
    prior = tuple(map(Q, affine["probes"][affine["pair_upper_probe"]]["shift_mm"]))
    probes = study["pair_witnesses"]
    scale_uppers, knots_checked, stationary_checked = [], 0, 0
    for probe, shifts in zip(probes, (prior, (0, 0), (-d/2, d/2)), strict=True):
        beta, slope = [Q(probe[k]) for k in ("quadratic_coefficient_per_mm", "linear_coefficient")]
        need(tuple(map(Q, probe["shifts_mm"])) == shifts and all(abs(s) <= radius for s in shifts)
             and abs(beta) <= Q(plan["witness_search_bow_coefficient_bound_per_mm"]), "admissible full-strip trial")
        (low, high), knots, stationary = continuous_range(frames, strip, shifts, beta, slope)
        width = high-low
        least_deviation = 1-delta/width if width > delta else Q(0)
        need([low, high] == list(map(Q, probe["residual_range_mm"])) and width == Q(probe["width_mm"])
             and least_deviation == Q(probe["scale_deviation"]), "attainment across all segments between knots")
        scale_uppers.append(least_deviation)
        knots_checked += knots
        stationary_checked += stationary
    upper = min(scale_uppers)
    joint = Q(old["five_frame_minimum_radius"][1])
    need(upper <= Q(old["pair_minimum_radius"][1]) and 0 <= scale_lower <= upper <= joint
         and list(map(Q, study["pair_scale_deviation"])) == [scale_lower, upper]
         and list(map(Q, study["five_frame_scale_deviation"])) == [scale_lower, joint], "full-strip scale enclosures")
    return {"status": "PASS", "relative_intervals_verified": len(study["projection"]["leaves"]),
            "contrast_pieces_verified": pieces, "witness_knots_verified": knots_checked,
            "witness_stationary_points_verified": stationary_checked,
            "pair_scale_deviation": [scale_lower, upper], "five_frame_scale_deviation": [scale_lower, joint]}
