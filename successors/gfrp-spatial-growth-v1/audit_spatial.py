"""Audit spatial growth by literal rows, weighted interpolation and affine clips."""

import argparse
from bisect import bisect_right
from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction as Q
from heapq import merge
from itertools import pairwise
from typing import NamedTuple

from run_spatial import admit, bind, encode, evaluate, need, recorded


class Profile(NamedTuple):
    positions: tuple
    extension: tuple

    def at(self, y):
        i = bisect_right(self.positions, y) - 1
        need(0 <= i, "no coordinate extrapolation")
        if self.positions[i] == y:
            return self.extension[i]
        need(i + 1 < len(self.positions), "no coordinate extrapolation")
        left, right = self.positions[i:i + 2]
        a, b = self.extension[i:i + 2]
        return ((right - y) * a + (y - left) * b) / (right - left)


def literal_rows(path):
    with path.open(encoding="ascii", newline="") as stream:
        entries = [(Q(Decimal(y)), Q(Decimal(x))) for x, y in csv.reader(stream, strict=True)]
    y, x = zip(*entries, strict=True)
    need(len(y) > 1 and all(a < b for a, b in pairwise(y)), "literal transverse ordering")
    return Profile(y, x)


def halfspace(u, v, cutoff, width, inclusive):
    lo, hi = min(u, v), max(u, v)
    if lo == hi:
        return width if lo < cutoff or inclusive and lo == cutoff else Q(0)
    return width * min(Q(1), max(Q(0), (cutoff - lo) / (hi - lo)))


def area(curve, lo, hi):
    total = Q(0)
    for (a, u), (b, v) in pairwise(zip(curve.positions, curve.extension, strict=True)):
        x, y = max(lo, a), min(hi, b)
        if x < y:
            total += (y - x) * u + ((y - a)**2 - (x - a)**2) * (v - u) / (2 * (b - a))
    return total


def independent_metrics(curves, weights, layout, band, scale, counts):
    metrics, widths = {}, None
    for label, (lo, hi) in zip(("left", "strip", "right", "common"),
                               (*pairwise(layout), (layout[0], layout[-1])), strict=True):
        grid = dict.fromkeys(y for y in merge((lo, hi), *(c.positions for c in curves)) if lo <= y <= hi)
        values = [(y, sum(c.at(y) * w for c, w in zip(curves, weights, strict=True))) for y in grid]
        bounds = [x for _, x in values]
        metrics[label] = {"minimum": min(bounds), "maximum": max(bounds),
                          "mean": sum(w * area(c, lo, hi) for c, w in zip(curves, weights, strict=True)) / (hi - lo)}
        counts["spatial_regions_checked"] += 1
        counts["affine_pieces_checked"] += len(values) - 1
        if label == "strip" and band is not None:
            below, upto = Q(0), Q(0)
            for (a, u), (b, v) in pairwise(values):
                below += halfspace(u, v, band[0], b - a, False)
                upto += halfspace(u, v, band[1], b - a, True)
            tallies = {"below": below, "inside": upto - below, "above": hi - lo - upto}
            widths = {name: [(q * scale).__floor__(), (q * scale).__ceil__()] for name, q in tallies.items()}
            counts["coupon_strips_checked"] += 1
    return metrics, widths


def audit(plan, previous, files, study, saved, pin):
    counts = Counter()

    def read_one(path):
        curve = literal_rows(path)
        counts["profile_rows_checked"] += len(curve.positions)
        counts["profiles_checked"] += 1
        return curve

    def measure(*args):
        return independent_metrics(*args, counts)

    def check_offsets(weights, regions, margins):
        for k, data in regions.items():
            e = margins[k]
            signs = [-e if w > 0 else e for w in weights]
            at_threshold = data["minimum"] + sum(w * shift for w, shift in zip(weights, signs, strict=True))
            need(at_threshold == min(0, data["minimum"]), "attaining per-image offset")
            if e:
                need(data["minimum"] > (e / 2) * sum(map(abs, weights)), "smaller allowance cannot erase slowdown")
            counts["offset_thresholds_checked"] += 1

    expected = evaluate(plan, previous, files, study, pin, read_one, measure, verify_offsets=check_offsets)
    need(encode(saved) == encode(expected), "independent exact spatial-growth result")
    return {"status": "PASS", **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind()
    result = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    checked = audit(*inputs, result, args.freeze_sha256)
    print(encode(checked | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
