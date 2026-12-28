"""Sharp interpolation bounds in the integrated slope-cap coordinate."""

from bisect import bisect_right
from fractions import Fraction as Q
from itertools import accumulate, combinations
from typing import NamedTuple


class Metric(NamedTuple):
    x: tuple
    caps: tuple
    s: tuple

    @classmethod
    def make(cls, edges, caps):
        if (not caps or len(edges) != len(caps) + 1
                or any(b <= a for a, b in zip(edges, edges[1:])) or min(caps) <= 0):
            raise ValueError("ordered edges and positive slope caps")
        spans = [(b - a) * k for a, b, k in zip(edges, edges[1:], caps)]
        return cls(tuple(edges), tuple(caps), tuple(accumulate(spans, initial=Q(0))))

    def to_metric(self, x):
        if not self.x[0] <= x <= self.x[-1]:
            raise ValueError("inside source width")
        i = min(bisect_right(self.x, x) - 1, len(self.caps) - 1)
        return self.s[i] + (x - self.x[i]) * self.caps[i]

    def to_physical(self, s):
        if not self.s[0] <= s <= self.s[-1]:
            raise ValueError("inside slope distance")
        i = min(bisect_right(self.s, s) - 1, len(self.caps) - 1)
        return self.x[i] + (s - self.s[i]) / self.caps[i]

    def optimal_sites(self):
        return tuple(self.to_physical(self.s[-1] * Q(j, 6)) for j in (1, 3, 5))


def slope_profile(curve, edges):
    peaks = [Q(0)] * (len(edges) - 1)
    for a, b, f0, f1 in zip(curve.positions, curve.positions[1:],
                            curve.extension, curve.extension[1:]):
        slope = abs(f1 - f0) / (b - a)
        for i, (lo, hi) in enumerate(zip(edges, edges[1:])):
            if max(a, lo) < min(b, hi):
                peaks[i] = max(peaks[i], slope)
    return peaks


def radius(sites, end):
    return max(sites[0], end - sites[-1], *((b - a) / 2 for a, b in zip(sites, sites[1:])))


def bounds(sites, values, end, r):
    if (not sites or len(sites) != len(values) or not 0 <= sites[0] <= sites[-1] <= end
            or any(b <= a for a, b in zip(sites, sites[1:])) or r < 0):
        raise ValueError("admissible sparse reading inputs")
    excess = max((abs(values[i] - values[j]) - (sites[j] - sites[i])
                  for i, j in combinations(range(len(sites)), 2)), default=Q(0))
    if excess > 2 * r:
        return {"status": "contradiction", "minimum_consistent_radius_mm": excess / 2}
    heights = [min(v + r + abs(x - s) for s, v in zip(sites, values, strict=True)) for x in sites]
    candidates = [(heights[0] + sites[0], Q(0)), (heights[-1] + end - sites[-1], end)]
    for a, b, h0, h1 in zip(sites, sites[1:], heights, heights[1:]):
        peak_at = (a + b + h1 - h0) / 2
        if not a <= peak_at <= b:
            raise ValueError("tightened probe heights obey the slope cap")
        candidates.append(((h0 + h1 + b - a) / 2, peak_at))
    upper, where = max(candidates)
    lower = max(values) - r
    if not 0 <= upper - lower <= 2 * r + radius(sites, end):
        raise ValueError("sharp peak bounds respect the design width")
    return {"status": "bounded", "lower_mm": lower, "upper_mm": upper, "width_mm": upper - lower,
            "upper_peak_s_mm": where, "minimum_consistent_radius_mm": max(Q(0), excess / 2),
            "all_perturbations_consistent": excess <= 0,
            "maximum_lower_with_reading_error_mm": lower + r,
            "minimum_upper_with_reading_error_mm": upper - r}
