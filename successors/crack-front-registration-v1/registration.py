"""Sharp two-image peak-advance bounds with affine registration errors."""

from fractions import Fraction as Q
from itertools import combinations, product
from typing import NamedTuple


class Layout(NamedTuple):
    sites: tuple
    width: Q
    rise: Q
    fall: Q
    diameter: Q

    def lines(self, readings):
        return [(y, Q(1, 2) - x / self.width) for x, y in zip(self.sites, readings, strict=True)]


def tilt_domain(layout, readings, tilt_cap, local):
    lo, hi = -tilt_cap, tilt_cap
    margin = layout.diameter + 2 * local
    for (x, u), (y, v) in combinations(zip(layout.sites, readings, strict=True), 2):
        length, change = y - x, v - u
        relative = length / layout.width
        lo = max(lo, (change - layout.rise * length - margin) / relative)
        hi = min(hi, (change + layout.fall * length + margin) / relative)
    return lo, hi


def peak_gaps(layout, readings):
    sites, width, p, m, _ = layout
    readings = layout.lines(readings)
    for index, (lo, hi) in enumerate(zip((Q(0), *sites), (*sites, width), strict=True)):
        left = [(b - p * x, a) for x, (b, a) in zip(sites[:index], readings[:index], strict=True)]
        right = [(b + m * x, a) for x, (b, a) in zip(sites[index:], readings[index:], strict=True)]
        lines = [(b + p * hi, a) for b, a in left] + [(b - m * lo, a) for b, a in right]
        if p + m:
            lines.extend(((m * a + p * c) / (m + p), (m * b + p * d) / (m + p))
                         for (a, b), (c, d) in product(left, right))
        yield lines


def max_of_floor(lines, domain):
    lo, hi = domain
    tilts = {lo, hi}
    for (b, a), (d, c) in combinations(set(lines), 2):
        if a != c:
            cross = (d - b) / (a - c)
            if lo < cross < hi:
                tilts.add(cross)
    return max(min(b + a * tilt for b, a in lines) for tilt in tilts)


def independent_peak(layout, readings, domain, local):
    lower = -max_of_floor([(-b, -a) for b, a in layout.lines(readings)], domain) - local
    upper = max(max_of_floor(lines, domain) for lines in peak_gaps(layout, readings)) + layout.diameter + local
    return lower, upper


def shared_upper_difference(layout, upper, lower, domain):
    floors = layout.lines(lower)
    return max(max_of_floor([(b - d, a - c) for (b, a), (d, c) in product(lines, floors)], domain)
               for lines in peak_gaps(layout, upper))


def compare(layout, early, late, offset, tilt, local):
    a, b = [tilt_domain(layout, row, tilt, local) for row in (early, late)]
    shared = max(a[0], b[0]), min(a[1], b[1])
    report = {"early_tilt_mm": a, "late_tilt_mm": b, "shared_tilt_mm": shared,
              "affine_free": None, "shared_offset": None, "shared_offset_and_tilt": None}
    if a[0] > a[1] or b[0] > b[1]:
        return report
    before, after = [independent_peak(layout, row, domain, local)
                     for row, domain in ((early, a), (late, b))]
    free = after[0] - before[1], after[1] - before[0]
    report.update({"affine_free": (free[0] - 2 * offset, free[1] + 2 * offset), "shared_offset": free})
    if shared[0] <= shared[1]:
        span = layout.diameter + 2 * local
        lo = -shared_upper_difference(layout, early, late, shared) - span
        hi = shared_upper_difference(layout, late, early, shared) + span
        if not free[0] <= lo <= hi <= free[1]:
            raise ValueError("sharing cannot widen the exact advance interval")
        report["shared_offset_and_tilt"] = lo, hi
    return report
