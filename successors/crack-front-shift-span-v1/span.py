"""Enclose the common-center minimum using exact contrast ranges."""

from bisect import bisect_left, bisect_right
from functools import cache
from heapq import heappop, heappush


def clipped(left, right, residual, radius):
    return max(-radius, left - residual), min(radius, right + residual)


class Ranges:
    def __init__(self, contrast, radius):
        self.contrast = contrast
        self.shifts = sorted(contrast.candidates(-radius, radius))
        self.values = [(contrast.at(x), x) for x in self.shifts]

    @cache
    def extrema(self, lo, hi):
        i, j = bisect_left(self.shifts, lo), bisect_right(self.shifts, hi)
        candidates = self.values[i:j] + [(self.contrast.at(lo), lo), (self.contrast.at(hi), hi)]
        return min(candidates), max(candidates)


def bound(radius, tolerance, cap, evaluate, independent_lower):
    # Include nominal center and the two calibration endpoints in every arm.
    chosen = min((evaluate(s, s, witness=True) for s in (-radius, radius * 0, radius)),
                 key=lambda card: card["rate"])
    root = evaluate(-radius, radius, witness=False)
    heap = [(root["lower"], -radius, radius, root)]
    splits = 0
    # Every heap cell stays in the proof, including those above the incumbent.
    while splits < cap and chosen["rate"] - max(independent_lower, heap[0][0]) > tolerance:
        _, left, right, _ = heappop(heap)
        mid = (left + right) / 2
        for lo, hi in ((left, mid), (mid, right)):
            cell = evaluate(lo, hi, witness=False)
            heappush(heap, (cell["lower"], lo, hi, cell))
            if cell["lower"] < chosen["rate"]:
                candidate = evaluate((lo + hi) / 2, (lo + hi) / 2, witness=True)
                if candidate["rate"] < chosen["rate"]:
                    chosen = candidate
        splits += 1
    lower = max(independent_lower, heap[0][0])
    return {"lower": lower, "upper": chosen["rate"], "witness": chosen, "bisections": splits,
            "within_tolerance": chosen["rate"] - lower <= tolerance,
            "cover": [cell for _, _, _, cell in sorted(heap, key=lambda item: item[1])]}
