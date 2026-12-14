"""Exact area contrasts of translated piecewise-affine detected fronts."""

from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from itertools import accumulate
from typing import NamedTuple


WEIGHTS = (-1, 2, -2, 1)


class Contrast(NamedTuple):
    knots: tuple
    polynomials: tuple

    def piece(self, shift):
        index = min(bisect_right(self.knots, shift) - 1, len(self.polynomials) - 1)
        return self.polynomials[index]

    def at(self, shift):
        a, b, c = self.piece(shift)
        return (a * shift + b) * shift + c

    def candidates(self, lo, hi):
        marks = sorted({lo, hi, *(x for x in self.knots if lo < x < hi)})
        return set(marks) | {
            x for left, right in zip(marks, marks[1:])
            for x in stationary(self.piece(left)[:2], left, right)
        }


def stationary(quadratic, lo, hi):
    a, b = quadratic
    if a:
        root = -b / (2 * a)
        if lo < root < hi:
            return (root,)
    return ()


def project(curve, edges, radius):
    y, h = curve
    if not y[0] <= edges[0] - radius < edges[-1] + radius <= y[-1]:
        raise ValueError("shift support lies outside the measured curve")
    prefix = tuple(accumulate(((b - a) * (g + f) / 2
                               for a, b, g, f in zip(y, y[1:], h, h[1:])), initial=Q(0)))

    def primitive(at):
        index = bisect_right(y, at) - 1
        return prefix[index] + (at - y[index]) * (h[index] + curve.at(at)) / 2

    def area(shift):
        return sum(w * primitive(edge + shift) for w, edge in zip(WEIGHTS, edges))

    def derivative(shift):
        return sum(w * curve.at(edge + shift) for w, edge in zip(WEIGHTS, edges))

    knots = sorted({-radius, radius, *(position - edge for edge in edges
                                       for position in y if abs(position - edge) < radius)})
    polynomials = []
    for left, right in zip(knots, knots[1:]):
        slope = derivative(left)
        a = (derivative(right) - slope) / (2 * (right - left))
        b = slope - 2 * a * left
        polynomials.append((a, b, area(left) - (a * left + b) * left))
    if not polynomials:
        polynomials.append((Q(0), Q(0), area(Q(0))))
    return Contrast(tuple(knots), tuple(polynomials)), primitive(edges[-1]) - primitive(edges[0])


def bounds(earlier, later, radius, drift):
    """Extremize the contrast difference with the joint shift constraint."""
    pairs = set()
    fixed_earlier = sorted(earlier.candidates(-radius, radius))
    earlier_values = [(earlier.at(x), x) for x in fixed_earlier]
    for fixed in later.candidates(-radius, radius):
        lo, hi = max(-radius, fixed - drift), min(radius, fixed + drift)
        start, end = bisect_left(fixed_earlier, lo), bisect_right(fixed_earlier, hi)
        options = earlier_values[start:end] + [(earlier.at(lo), lo), (earlier.at(hi), hi)]
        pairs.update(((min(options)[1], fixed), (max(options)[1], fixed)))
    for shift in {-drift, drift}:
        lo, hi = max(-radius, -radius - shift), min(radius, radius - shift)
        marks = sorted({lo, hi, *(x for x in earlier.knots if lo < x < hi),
                        *(x - shift for x in later.knots if lo < x - shift < hi)})
        pairs.update((x, x + shift) for x in marks)
        for left, right in zip(marks, marks[1:]):
            a0, b0, _ = earlier.piece(left)
            a1, b1, _ = later.piece(left + shift)
            pairs.update((x, x + shift) for x in stationary((a1 - a0, 2 * a1 * shift + b1 - b0),
                                                            left, right))
    scored = [(later.at(second) - earlier.at(first), first, second) for first, second in pairs]
    return min(scored), max(scored)
