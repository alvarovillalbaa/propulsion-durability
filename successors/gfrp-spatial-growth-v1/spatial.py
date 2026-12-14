"""Integrate signed crack-front growth and find exact threshold crossings."""

from fractions import Fraction as Q
from itertools import pairwise


def project(curves, weights, edges):
    left, right = edges[0], edges[-1]
    grid = sorted(set(edges) | {y for curve in curves for y in curve.positions if left < y < right})
    return [(y, sum(w * c.at(y) for w, c in zip(weights, curves, strict=True))) for y in grid]


def within_width(nodes, thresholds):
    low, high = thresholds
    tally = [Q(0), Q(0), Q(0)]
    for (a, u), (b, v) in pairwise(nodes):
        cuts = {Q(0), Q(1)}
        if u != v:
            cuts.update((level - u) / (v - u) for level in thresholds if min(u, v) < level < max(u, v))
        for left, right in pairwise(sorted(cuts)):
            x = u + (v - u) * (left + right) / 2
            i = 0 if x < low else 2 if x > high else 1
            tally[i] += (b - a) * (right - left)
    return tally


def width_enclosures(tally, scale):
    bounds = {}
    for label, measure in zip(("below", "inside", "above"), tally, strict=True):
        ticks, remainder = divmod(measure.numerator * scale, measure.denominator)
        bounds[label] = [ticks, ticks + bool(remainder)]
    return bounds


def signed_integral(curve, left, right):
    inside = [(left, curve.at(left)), *((y, x) for y, x in zip(curve.positions, curve.extension, strict=True)
              if left < y < right), (right, curve.at(right))]
    return sum((b - a) * (u + v) / 2 for (a, u), (b, v) in pairwise(inside))


def measurements(curves, weights, layout, band, scale):
    nodes = project(curves, weights, layout)
    spans = (*pairwise(layout), (layout[0], layout[-1]))
    metrics, widths = {}, None
    for label, (left, right) in zip(("left", "strip", "right", "common"), spans, strict=True):
        section = [(y, x) for y, x in nodes if left <= y <= right]
        values = [x for _, x in section]
        area = sum(w * signed_integral(curve, left, right) for curve, w in zip(curves, weights, strict=True))
        metrics[label] = {"minimum": min(values), "maximum": max(values), "mean": area / (right - left)}
        if label == "strip" and band is not None:
            widths = width_enclosures(within_width(section, band), scale)
    return metrics, widths
