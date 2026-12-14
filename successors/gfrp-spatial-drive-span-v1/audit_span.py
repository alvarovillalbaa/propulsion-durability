"""Audit the rate projection, exact figure widths and ordinate-error certificates."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
import sys

from run_span import admit, arguments, bind, encode, need, recorded
from audit import audit_cover, triangle_value


def union(supports):
    start, stop = sorted(supports)[0]
    joined = []
    for low, high in sorted(supports)[1:]:
        if low > stop:
            joined.append((start, stop))
            start, stop = low, high
        else:
            stop = max(stop, high)
    return joined + [(start, stop)]


def projection(coupons, saved):
    centers = coupons["centers"]
    values = {e: tuple(track[e] for track in coupons["rates"].values()) for e in centers}
    energy = [(e,e) for e in centers]
    rate = [(min(v), max(v)) for v in values.values()]
    for a,b in pairwise(centers):
        if b-a == coupons["width"]:
            data = values[a]+values[b]
            rate.append((min(data),max(data)))
            energy.append((a,b))
    projected = union(rate)
    need(projected == [tuple(map(Q,saved["rate_interval_mm_per_cycle"]))], "same connected rate band by original center chords")
    need(union(energy) == [tuple(map(Q,v)) for v in saved["energy_support_J_m2"]], "no interpolation across missing energy")
    low, high = projected[0]
    a,b = (Q(saved[k]) for k in ("low_rate_energy_J_m2","high_rate_energy_J_m2"))
    need(min(values[a]) == low and max(values[b]) == high
         and a == min(e for e,v in values.items() if min(v) == low)
         and b == min(e for e,v in values.items() if max(v) == high), "a measured coupon coordinate reaches each rate endpoint")
    energy_star,x,y = map(Q,saved["max_single_band"])
    widths = {e:max(v)-min(v) for e,v in values.items()}
    need((x,y) == (min(values[energy_star]),max(values[energy_star]))
         and y-x == max(widths.values()) and energy_star == min(e for e,w in widths.items() if w == y-x),
         "maximum single-energy width over each affine donor chord")
    return low, high, energy_star, y-x, len(rate)


def audit(bound, result):
    plan, inherited, prior, coupons = bound
    protocol, specimens, strip, radius, _ = inherited
    low, high, energy, single_width, projections = projection(coupons, result["coupon_support"])
    rate_span = high-low
    allowance = Q(plan["reading_allowance_per_frame_mm"])
    count = Counter(primitive_rate_projections=projections)
    for row, earlier in zip(result["intervals"], prior["intervals"], strict=True):
        role = earlier["specimen"], earlier["cycles"]
        need((row["specimen"],row["cycles"]) == role, "preserved source intervals")
        name, (first,last) = role
        elapsed = last-first
        by_frame = dict(zip(protocol["checkpoints"][name], specimens[name], strict=True))
        early, late = by_frame[first], by_frame[last]
        knots = sorted(set(strip) | {y for curve in (early,late) for y in curve.positions if strip[0] < y < strip[1]})
        fit = row["nominal_clipping_witness"]
        slope, intercept = Q(fit["tilt_mm_per_mm"]), Q(fit["intercept_mm"])

        def observed(y):
            return late.at(y)-early.at(y)

        fixed = [observed(y)-slope*y-intercept for y in knots]
        w = Q(row["nominal_affine_width_mm"])
        need((min(fixed),max(fixed)) == tuple(map(Q,fit["unclipped_extrema_mm"]))
             and max(fixed)-min(fixed) == w, "primal affine correction attained on the measured strip")
        witness = earlier["nominal"]["triangle_mm"]
        need((w == 0 and witness is None) or
             (w > 0 and abs(triangle_value(observed,tuple(map(Q,witness)))) == w), "matching lower width from a contrast")
        I0,I1 = elapsed*low,elapsed*high
        corrected = [min(I1,max(I0,value)) for value in fixed]
        delta = max(abs(x-y) for x,y in zip(fixed,corrected,strict=True))/2
        need(delta == Q(row["minimum_nominal_reading_allowance_mm"]) ==
             max(Q(0),(w-(I1-I0))/4), "explicit clipping attains the sharp error radius")
        choice = row["constant_energy_width_control_J_m2"]
        need((choice is None and w > elapsed*single_width) or
             (choice is not None and Q(choice) == energy and w <= elapsed*single_width),
             "single-band width contrasted on the same affine profile")
        active = name == protocol["target"] and earlier["independent_shift"]["unresolved_leaves"] == 0
        need(active == ("with_independent_shifts" in row), "registered shift comparison roster")
        if active:
            current = row["with_independent_shifts"]
            audit_cover(current, early, late, strip, radius, plan["maximum_shift_rectangle_depth"],
                        rate_span + 4*allowance/elapsed, elapsed, w, count)
            low_width = Q(current["lower_width_mm"])
            needed = Q(current["minimum_reading_allowance_lower_mm"])
            need(needed == max(Q(0),(low_width-elapsed*rate_span)/4) and needed <= delta,
                 "global readout-error lower bound, with an attained nominal upper bound")
            count["independent_shift_intervals"] += 1
            count["strict_exclusions_at_registered_reading_allowance"] += current["unresolved_leaves"] == 0
        count["nominal_intervals"] += 1
        count["profile_ordinates_checked"] += len(knots)
    return {"status":"PASS", **count}


if __name__ == "__main__":
    args = arguments(False)
    bound, freeze = bind()
    marker = admit(freeze,args.freeze_sha256)
    result = recorded(marker,args.study_sha256)
    need(all(result[k] == v for k,v in marker.items()), "same study identity")
    sys.stdout.buffer.write(encode(audit(bound,result) | {"study_sha256":args.study_sha256}))
