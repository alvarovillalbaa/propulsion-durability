"""Independently audit each affine-width witness and shift-domain cover."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
import sys

from study import admitted, arguments, bind, encode, need, recorded


def span(values):
    return min(values), max(values)


def triangle_value(read_height, triangle):
    a, b, c = triangle
    return (read_height(b)*(c-a) - read_height(a)*(c-b) - read_height(c)*(b-a))/(c-a)


def range_from_source(curve, triangle, domain):
    left, right = domain
    events = [left, right]
    for knot in curve.positions:
        for y in triangle:
            if y+left < knot < y+right:
                events.append(knot-y)
    estimates = [triangle_value(lambda y: curve.at(y+shift), triangle) for shift in events]
    return span(estimates), len(events)


def rectangle(radius, path):
    domains = []
    for decisions in (path[::2], path[1::2]):
        denominator = 1 << len(decisions)
        index = int(decisions or "0", 2)
        domains.append(tuple((Q(2*x, denominator)-1)*radius for x in (index, index+1)))
    return domains


def audit_cover(robust, a, b, strip, radius, max_depth, coupon_width, elapsed, nominal, counts):
    paths = sorted(leaf["path"] for leaf in robust["cover"])
    need(all(set(p) <= {"0","1"} and len(p) <= max_depth for p in paths)
         and sum(Q(1, 1 << len(p)) for p in paths) == 1
         and all(not b.startswith(a) for a, b in pairwise(paths)), "complete nonoverlapping shift cover")
    widths = []
    for leaf in robust["cover"]:
        triangle = leaf["triangle_mm"]
        if triangle is None:
            lower = Q(0)
        else:
            triangle = tuple(map(Q, triangle))
            x, y, z = triangle
            need(strip[0] <= x < y < z <= strip[1], "three distinct measured positions")
            u, v = rectangle(radius, leaf["path"])
            sa, na = range_from_source(a, triangle, u)
            sb, nb = range_from_source(b, triangle, v)
            need(sa == tuple(map(Q, leaf["early_contrast_mm"])) and sb == tuple(map(Q, leaf["late_contrast_mm"])),
                 "independent signed contrast event ranges")
            lower = max(Q(0), sb[0]-sa[1], sa[0]-sb[1])
            counts["contrast_event_values"] += na+nb
        need(lower == Q(leaf["lower_width_mm"]) and
             (lower > coupon_width*elapsed or len(leaf["path"]) == max_depth), "leaf bound and registered closure")
        widths.append(lower)
    observed_low = min(widths)
    need(observed_low == Q(robust["lower_width_mm"]) <= nominal == Q(robust["nominal_upper_width_mm"])
         and robust["unresolved_leaves"] == sum(x <= coupon_width*elapsed for x in widths)
         and Q(robust["minimum_extra_rate_mm_per_cycle"]) == max(0, (observed_low/elapsed-coupon_width)/2),
         "global independent-shift certificate and widening units")
    counts["shift_rectangles"] += len(paths)


def audit(inputs, saved):
    plan, profiles, strip, radius, coupon = inputs
    need(Q(saved["coupon_width_mm_per_cycle"]) == coupon, "same supported maximum coupon width")
    records = iter(saved["intervals"])
    counts = Counter()
    for name, curves in profiles.items():
        for (c0, c1), (a, b) in zip(pairwise(plan["checkpoints"][name]), pairwise(curves), strict=True):
            row = next(records)
            need(row["specimen"] == name and row["cycles"] == [c0, c1], "same ordered material cohort")
            nodes = set(strip)
            nodes.update(y for curve in (a,b) for y in curve.positions if strip[0] < y < strip[1])

            def height(y):
                return b.at(y) - a.at(y)

            left, right = span([height(y) for y in nodes])
            fit = row["nominal"]
            m = Q(fit["slope"])
            bottom, top = span([height(y)-m*y for y in nodes])
            width = Q(fit["width_mm"])
            need(width == top-bottom and right-left == Q(row["uncorrected_width_mm"])
                 and row["merged_knots"] == len(nodes), "continuous primal upper width from all original knots")
            triple = fit["triangle_mm"]
            if width == 0:
                need(triple is None, "nonnegative zero-width certificate")
            else:
                a0, b0, c0_pos = map(Q, triple)
                need(strip[0] <= a0 < b0 < c0_pos <= strip[1] and
                     abs(triangle_value(height, (a0, b0, c0_pos))) == width,
                     "dual width lower bound invariant under every affine correction")
            elapsed = c1-c0
            need(Q(row["nominal_minimum_extra_rate_mm_per_cycle"]) == max(0, (width/elapsed - coupon)/2),
                 "nominal width and coupon rate comparison")
            if name == plan["target"]:
                audit_cover(row["independent_shift"], a, b, strip, radius, plan["maximum_rectangle_depth"],
                            coupon, elapsed, width, counts)
            counts["nominal_intervals"] += 1
            counts["nominal_union_knots"] += len(nodes)
    need(next(records, None) is None, "all advertised roles reproduced")
    return {"status": "PASS", **counts}


if __name__ == "__main__":
    args = arguments(False)
    inputs, freeze = bind()
    marker = admitted(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    need(all(saved[k] == v for k, v in marker.items()), "same capture marker")
    sys.stdout.buffer.write(encode(audit(inputs, saved) | {"study_sha256": args.study_sha256}))
