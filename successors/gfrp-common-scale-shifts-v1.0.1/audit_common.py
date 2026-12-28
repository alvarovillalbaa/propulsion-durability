"""Verify three-point lower bounds and attained two- and five-frame fits."""

from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
from unittest.mock import patch

from audit import rectangle
import audit_scale
from run_common import need, previous


def audit_point(proof, frames, strip, limit, permitted, counts):
    a, b = map(Q, proof["shift_mm"])
    need(abs(a) <= limit and abs(b) <= limit, "valid independent shift point")
    y = set(strip)
    for curve, shift in zip(frames, (a, b), strict=True):
        y.update(x-shift for x in curve.positions if strip[0] < x-shift < strip[1])
    slope = Q(proof["slope"])
    intercepts = [frames[1].at(x+b) - frames[0].at(x+a) - slope*x for x in y]
    actual_width = max(intercepts) - min(intercepts)
    need(Q(proof["width_mm"]) == actual_width and Q(proof["min_intercept_mm"]) == min(intercepts),
         "all exact source knots fit the optimal parallel lines")
    triplet = [(Q(x), Q(w)) for x, w in proof["dual"]]
    if triplet:
        need(len(triplet) == 3 and len({x for x,w in triplet}) == 3 and
             all(strip[0] <= x <= strip[1] for x, w in triplet) and
             sum(w for _, w in triplet) == sum(x*w for x,w in triplet) == 0 and
             sum(w for _,w in triplet if w > 0) == 1, "same normalized affine-annihilating dual")
        dual = sum(w*(frames[1].at(x+b)-frames[0].at(x+a)) for x,w in triplet)
    else:
        dual = Q(0)
    need(dual == actual_width > 0 or dual == actual_width == 0, "upper and lower strip width match")
    r = Q(proof["minimum_radius"])
    need(0 <= r < 1 and (1-r)*actual_width <= permitted and (r == 0 or (1-r)*actual_width == permitted),
         "exact scale factor attains the width limit")
    counts["complete_point_knots_checked"] += len(y)
    counts["pair_points_verified"] += 1


def audit_support(box, leaf, proof, frames, strip, permitted, counts):
    p = tuple(map(Q, proof["shift_mm"]))
    terms = [(Q(y), Q(w)) for y,w in proof["dual"]]
    mode = leaf["method"]
    actual = box
    if mode != "fixed":
        need(mode in ("early_locked", "late_locked") and terms, "known attached frame")
        frozen = int(mode == "late_locked")
        a,b = box[frozen]
        changes = p[frozen] - b, p[frozen] - a
        need(all(strip[0] <= x+changes[0] <= x+changes[1] <= strip[1] for x,_ in terms),
             "all translated comparison ordinates stay on the strip")
        actual = []
        for i, (a,b) in enumerate(box):
            actual.append((p[frozen], p[frozen]) if i == frozen else (a+changes[0], b+changes[1]))
        counts["attached_support_rectangles"] += 1
    minima = []
    for i, (curve, (a,b)) in enumerate(zip(frames, actual, strict=True)):
        knots = {a,b}
        for y, _ in terms:
            xs = curve.positions
            knots.update(x-y for x in xs[bisect_right(xs, a+y):bisect_left(xs, b+y)])
        minima.append(min(sum((2*i-1)*w*curve.at(y+x) for y,w in terms) for x in knots))
        counts["exact_shift_events_checked"] += len(knots)
    bound = sum(minima)
    r = Q(leaf["lower_radius"])
    need(minima == list(map(Q, leaf["column_minima_mm"])) and
         0 <= r < 1 and (r == 0 and bound <= permitted or r > 0 and (1-r)*bound == permitted),
         "independent exact lower scale radius on the full rectangle")
    counts["shift_rectangles_verified"] += 1


def audit(plan, context, study, marker):
    inputs, prior, inherited = context
    registration, data, _, width = inputs
    strip, limit = data[2:4]
    name, cycles = plan["specimen"], plan["decisive_pair_cycles"]
    frames = previous.source_frames(data, name, cycles)
    allowed = (cycles[1] - cycles[0])*width + 4*Q(registration["reading_allowance_mm"])
    nominal = next(p["nominal_common_radius"] for p in prior["intervals"] if p["cycles"] == cycles and p["specimen"] == name)
    need(all(study[k] == v for k,v in marker.items()) and Q(study["allowed_width_mm"]) == allowed and
         Q(study["probes"]["0,0"]["minimum_radius"]) == Q(nominal), "same coupled-scale model")
    counts = Counter()
    leaves = study["leaves"]
    paths = sorted(leaves)
    start = inherited["leaves"]
    need(paths and all(set(x) <= {"0","1"} and any(x.startswith(p) for p in start) for x in paths)
         and all(not b.startswith(a) for a,b in pairwise(paths))
         and sum(Q(1,1 << len(x)) for x in paths) == 1, "complete, disjoint refinement of the inherited rectangle cover")
    need(study["splits"] == len(paths) - len(start) and 0 <= study["splits"] <= plan["maximum_additional_rectangles_splits"],
         "same pre-registered search limit")
    visited = {path[:i] for path in paths for i in range(len(path)+1) if any(path[:i].startswith(p) for p in start)}
    for path in visited - set(paths):
        need({path+"0", path+"1"} <= visited, "every split keeps both descendants")

    def centre(path):
        return tuple((a+b)/2 for a,b in rectangle(limit,path))

    points = {"0,0": (Q(0), Q(0))}
    old_shift = tuple(map(Q, inherited["new_probes"][inherited["upper_probe"]]["shifts_mm"]))
    points[",".join(map(str, old_shift))] = old_shift
    for path in visited:
        p = centre(path)
        points[",".join(map(str,p))] = p
    probes = study["probes"]
    need(probes.keys() == points.keys(), "complete point roster of the rectangle tree")
    for key, proof in probes.items():
        need(tuple(map(Q, proof["shift_mm"])) == points[key], "point shifts match canonical identity")
        audit_point(proof, frames, strip, limit, allowed, counts)

    for path, leaf in leaves.items():
        key = leaf["probe"]
        ancestral = [centre(path[:k]) for k in range(len(path)+1) if path[:k] in visited]
        need(points[key] in ancestral, "certificate comes from the same spatial branch")
        audit_support(rectangle(limit,path), leaf, probes[key], frames, strip, allowed, counts)

    lower = max(Q(inherited["lower_radius"]), min(Q(leaf["lower_radius"]) for leaf in leaves.values()))
    upper, best = min((Q(p["minimum_radius"]), key) for key,p in probes.items())
    met = upper - lower <= Q(plan["target_radius_bracket_width"])
    need(study["target_met"] == met and (met or study["splits"] == plan["maximum_additional_rectangles_splits"])
         and 0 <= lower == Q(study["pair_lower_radius"]) <= upper == Q(study["pair_upper_radius"])
         and study["pair_upper_probe"] == best, "same attained pair bracket")

    joint = study["joint"]
    p = points[best]
    expected = {previous.probe_id(name, plan["whole_sequence_cycles"], qs, True): qs
                for qs in ((*p, Q(0), Q(0), Q(0)), (*p, p[1], p[1], p[1]))}
    need(not joint["probes"].keys() & joint["refusals"].keys()
         and joint["probes"].keys() | joint["refusals"].keys() == expected.keys(), "complete matched shared-scale joint probes")
    with patch.object(audit_scale, "decode", lambda key: (name, plan["whole_sequence_cycles"], expected[key], True)):
        for key, proof in joint["probes"].items():
            audit_scale.verify_probe(inputs,key,proof,counts)
    nominal = prior["joint"]["nominal"]["common"]
    ju, which = min([(Q(nominal["minimum_radius"]), nominal["probe"])] +
                    [(Q(proof["point"]["r"]), key) for key,proof in joint["probes"].items()])
    need(lower == Q(joint["lower_radius"]) <= upper <= ju == Q(joint["upper_radius"]) and which == joint["upper_probe"],
         "necessary pair bound and attaining five-frame witness")
    return {"status": "PASS", **counts, "target_met": met, "joint_proposal_refusals": len(joint["refusals"])}
