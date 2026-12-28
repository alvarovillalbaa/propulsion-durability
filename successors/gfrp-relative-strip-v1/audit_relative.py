"""Verify exact contrast covers and the inherited attaining registrations."""

from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
from unittest.mock import patch

import audit_scale
from audit_common import audit_point
from run_common import need, previous


def superlevel(a, b, value):
    """Closed subinterval of [0,1] where an affine interpolation is >= value."""
    if min(a, b) >= value:
        return Q(0), Q(1)
    if max(a, b) < value:
        return None
    crossing = (value-a)/(b-a)
    return (crossing, Q(1)) if b > a else (Q(0), crossing)


def audit_cover_piece(frames, terms, a, b, bound):
    events = {a, b}
    for triplet in terms:
        for y, _ in triplet:
            xs = frames[1].positions
            events.update(x-y for x in xs[bisect_right(xs, y+a):bisect_left(xs, y+b)])
    values = [tuple(sum(w*(frames[1].at(y+d)-frames[0].at(y)) for y, w in triplet)
                    for triplet in terms) for d in sorted(events)]
    attained = False
    for left, right in pairwise(values):
        ranges = [r for x, y in zip(left, right, strict=True) if (r := superlevel(x, y, bound)) is not None]
        ranges.sort()
        need(ranges and ranges[0][0] == 0 and max(high for _, high in ranges) == 1
             and (len(ranges) == 1 or ranges[0][1] >= ranges[1][0]), "both contrasts cover every real shift")
        below = [superlevel(-x, -y, -bound) for x, y in zip(left, right, strict=True)]
        if all(r is not None for r in below):
            attained |= max(low for low, _ in below) <= min(high for _, high in below)
    need(attained, "exact minimum of the two-contrast maximum is attained")
    return len(events)-1


def probe_roster(spans, h, budget):
    seen = set()
    pending = [(-2*h, 2*h)]
    splits = 0
    while pending:
        a, b = pending.pop()
        mid = (a+b)/2
        seen.add(str(mid))
        if (a, b) in spans:
            continue
        need(splits < budget, "complete registered dyadic cover")
        pending.extend(((a, mid), (mid, b)))
        splits += 1
    return seen, splits


def check_joint(inputs, plan, old, shifts, counts):
    name = plan["specimen"]
    cycles = plan["whole_sequence_cycles"]
    options = {previous.probe_id(name, cycles, xs, True): xs
               for xs in ((*shifts, Q(0), Q(0), Q(0)), (*shifts, shifts[1], shifts[1], shifts[1]))}
    key = old["upper_probe"]
    proof = old["probes"][key]
    with patch.object(audit_scale, "decode", lambda picked: (name, cycles, options[picked], True)):
        audit_scale.verify_probe(inputs, key, proof, counts)
    need(Q(proof["point"]["r"]) == Q(old["upper_radius"]), "same attaining five-frame scale")
    return Q(proof["point"]["r"])


def check_radius(bounds, lower, upper, allowed, width, hit_target, target):
    need(list(map(Q, bounds)) == [lower, upper] and 0 <= lower <= upper
         and (width <= allowed if lower == 0 else width*(1-lower) <= allowed)
         and hit_target == (upper-lower <= target), "same outward full-strip enclosure")


def audit(plan, old_plan, context, old, study, marker):
    inputs, _, _ = context
    cfg, data, _, rate_width = inputs
    left, right = data[2]
    h = data[3]
    core = left+h, right-h
    cycles = old_plan["decisive_pair_cycles"]
    allowed = (cycles[1]-cycles[0])*rate_width+4*Q(cfg["reading_allowance_mm"])
    need(all(study[k] == v for k, v in marker.items())
         and tuple(map(Q, study["fixed_strip_mm"])) == core and core[0] < core[1]
         and Q(study["allowed_width_mm"]) == allowed == Q(old["allowed_width_mm"])
         and list(map(Q, study["relative_shift_mm"])) == [-2*h, 2*h], "same projected scientific scope")
    frames = previous.source_frames(data, old_plan["specimen"], cycles)
    inherited = old["probes"][old["pair_upper_probe"]]
    shifts = tuple(map(Q, inherited["shift_mm"]))
    expected = [(Q(y)+shifts[0], Q(w)) for y, w in inherited["dual"]]
    anchored = [tuple(map(Q, term)) for term in study["anchored_triplet"]]
    need(anchored == expected and all(core[0] <= y <= core[1] for y, _ in anchored)
         and sum(w for _, w in anchored) == sum(y*w for y, w in anchored) == 0,
         "same affine-annihilating triplet within every absolute alignment")
    counts = Counter()
    audit_point(inherited, frames, data[2], h, allowed, counts)
    pair_upper = Q(old["pair_upper_radius"])
    joint_upper = check_joint(inputs, old_plan, old["joint"], shifts, counts)
    need(pair_upper == Q(inherited["minimum_radius"]) <= joint_upper, "same attaining pair radius")

    spans = {}
    cursor = -2*h
    for a, b, lower in study["cover"]:
        a, b, lower = map(Q, (a, b, lower))
        need(a == cursor < b <= 2*h, "contiguous exact relative-shift cover")
        spans[a, b] = lower
        cursor = b
    budget = plan["maximum_relative_shift_splits"]
    points, splits = probe_roster(spans, h, budget)
    probes = study["probes"]
    need(cursor == 2*h and len(spans) == splits+1 and splits == study["splits"] and probes.keys() == points,
         "whole dyadic domain and exact probe roster")
    for key, proof in probes.items():
        need(tuple(map(Q, proof["shift_mm"])) == (0, Q(key)), "fixed early axis and relative shift")
        audit_point(proof, frames, core, 2*h, allowed, counts)

    for (a, b), lower in spans.items():
        point = probes[str((a+b)/2)]
        local = [tuple(map(Q, x)) for x in point["dual"]]
        counts["contrast_pieces_verified"] += audit_cover_piece(frames, (anchored, local), a, b, lower)
    width = min(spans.values())
    witness = min(Q(p["width_mm"]) for p in probes.values())
    lower = max(Q(old["pair_lower_radius"]), 1-allowed/width if width > allowed else Q(0))
    target = Q(plan["target_radius_bracket_width"])
    need(width <= witness and list(map(Q, study["projected_minimum_width_mm"])) == [width, witness]
         and (width == witness or lower == joint_upper or splits == budget), "projected enclosure and stopping rule")
    check_radius(study["pair_minimum_radius"], lower, pair_upper, allowed, width, study["pair_target_met"], target)
    check_radius(study["five_frame_minimum_radius"], lower, joint_upper, allowed, width, study["five_frame_target_met"], target)
    return {"status": "PASS", **counts, "relative_intervals_verified": len(spans),
            "pair_minimum_radius": [lower, pair_upper], "five_frame_minimum_radius": [lower, joint_upper],
            "pair_target_met": study["pair_target_met"], "five_frame_target_met": study["five_frame_target_met"]}
