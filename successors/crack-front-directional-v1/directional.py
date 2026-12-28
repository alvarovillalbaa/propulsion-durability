"""Exact directed defects, optimal probes and compatible peak ranges."""

from fractions import Fraction as Q
from itertools import pairwise
from typing import NamedTuple


class Active(NamedTuple):
    excess: Q
    shortest: Q
    longest: Q


def defect(curves, sign, slope):
    best = Active(Q(0), Q(0), Q(0))
    for curve in curves:
        minimum, first, last = None, None, None
        for x, value in zip(curve.positions, curve.extension, strict=True):
            ordinate = sign * value - slope * x
            if minimum is None or ordinate < minimum:
                minimum, first, last = ordinate, x, x
                continue
            excess = ordinate - minimum
            if excess > best.excess:
                best = Active(excess, x - last, x - first)
            elif excess == best.excess:
                best = Active(excess, min(best.shortest, x - last), max(best.longest, x - first))
            if ordinate == minimum:
                last = x
    return best


def raw_cap(curves, sign):
    segments = (sign * (w - v) / (y - x) for curve in curves
                for (x, v), (y, w) in pairwise(zip(curve.positions, curve.extension, strict=True)))
    return max(Q(0), max(segments, default=Q(0)))


def frontier(curves, sign):
    top = raw_cap(curves, sign)
    found = {Q(0): defect(curves, sign, Q(0)), top: defect(curves, sign, top)}
    if found[top].excess:
        raise ValueError("raw directional slope must admit donor group")
    queue = [(Q(0), top)] if top else []
    while queue:
        left, right = queue.pop()
        a, b = found[left], found[right]
        first = a.excess + left * a.shortest, a.shortest
        last = b.excess + right * b.longest, b.longest
        if first == last:
            continue
        if first[1] <= last[1]:
            raise ValueError("supporting derivatives must increase across a frontier")
        pivot = (first[0] - last[0]) / (first[1] - last[1])
        if not left < pivot < right:
            raise ValueError("distinct inside-facing supporting lines must intersect inside")
        scored = found[pivot] = defect(curves, sign, pivot)
        lower = first[0] - pivot * first[1]
        if scored.excess < lower:
            raise ValueError("frontier below a supporting constraint")
        if scored.excess > lower:
            queue.extend(((left, pivot), (pivot, right)))
    return tuple((slope, found[slope].excess) for slope in sorted(found))


def inverse(knots, diameter):
    if diameter >= knots[0][1]:
        return Q(0)
    for (a, s), (b, t) in pairwise(knots):
        if s >= diameter >= t:
            return a + (b - a) * (s - diameter) / (s - t)
    raise ValueError("tube diameter outside the certified frontier")


def directed_cover(rise, fall, width, count):
    return width * rise * fall / (count * (rise + fall)) if rise + fall else Q(0)


def optimal_layout(rise, fall, width, count):
    offset = rise / (rise + fall) if rise + fall else Q(1, 2)
    return tuple((i + offset) * width / count for i in range(count))


def fit(rises, falls, width, count):
    candidates = []
    for diameter in sorted({t for _, t in (*rises, *falls)}):
        rise = inverse(rises, diameter)
        fall = inverse(falls, diameter)
        score = diameter + directed_cover(rise, fall, width, count)
        candidates.append((score, diameter, rise, fall))
    return min(candidates), candidates


def excess(readings, sites, rise, fall):
    points = list(zip(sites, readings, strict=True))
    pairs = (max((b - a) - rise * (y - x), (a - b) - fall * (y - x))
             for i, (x, a) in enumerate(points) for y, b in points[i + 1:])
    return max(Q(0), max(pairs, default=Q(0)))


def upper(readings, sites, width, rise, fall):
    values = []
    for i in range(len(sites) + 1):
        lo = sites[i - 1] if i else Q(0)
        hi = sites[i] if i < len(sites) else width
        # Each side of a probe gap has just one active parallel cone.
        ascending = min((v - rise * x for x, v in zip(sites[:i], readings[:i], strict=True)), default=None)
        descending = min((v + fall * x for x, v in zip(sites[i:], readings[i:], strict=True)), default=None)
        if ascending is None:
            point = lo
        elif descending is None:
            point = hi
        elif rise + fall:
            point = min(hi, max(lo, (descending - ascending) / (rise + fall)))
        else:
            point = lo
        values.append(min(v + (rise * (point - x) if point >= x else fall * (x - point))
                          for x, v in zip(sites, readings, strict=True)))
    return max(values)


def peak_interval(readings, sites, width, rise, fall, diameter, error):
    violation = excess(readings, sites, rise, fall)
    if violation > diameter + 2 * error:
        return None
    return (max(readings) - error, upper(readings, sites, width, rise, fall) + diameter + error,
            violation <= diameter)
