"""Optimize the absolute axial offset on one path of crack-front frames."""

from fractions import Fraction as Q
from itertools import combinations

from drive import at, clip


def difference_lines(lower, upper, observed, spans):
    lows = [tuple(n * (v - lo) for v in lower) for (lo, _), n in zip(observed, spans, strict=True)]
    highs = [tuple(n * (v - hi) for v in upper) for (_, hi), n in zip(observed, spans, strict=True)]
    return lows, highs


def radius_lines(lows, highs, clearances):
    lines = [(Q(0), Q(0))]
    for i, j in combinations(range(len(lows) + 1), 2):
        lo = tuple(map(sum, zip(*lows[i:j], strict=True)))
        hi = tuple(map(sum, zip(*highs[i:j], strict=True)))
        lines.extend([tuple(v / 2 for v in lo), tuple(-v / 2 for v in hi)])
        if clearances is not None:
            lines.extend([tuple(v - clearances[j] for v in lo), tuple(-v - clearances[i] for v in hi)])
    return lines


def least_offsets(radius, lows, highs):
    n = len(lows) + 1
    return tuple(-radius + max(0, *(sum(lows[j:i]) for j in range(i)),
                                *(-sum(highs[i:j]) for j in range(i + 1, n)))
                 for i in range(n))


def cell_minima(cells, observed, spans, clearances):
    for left, right, lower, upper in cells:
        lows, highs = difference_lines(lower, upper, observed, spans)
        domain = (Q(0), Q(1))
        for low, high in zip(lows, highs, strict=True):
            domain = clip(domain, tuple(a - b for a, b in zip(low, high, strict=True)))
            if domain is None:
                break
        if domain is None:
            continue
        lines = radius_lines(lows, highs, clearances)
        start, end = domain
        candidates = {start, end}
        for (a, b), (c, d) in combinations(lines, 2):
            if b - a != d - c:
                crossing = Q(c - a, b - a - d + c)
                if start < crossing < end:
                    candidates.add(crossing)
        minimum = min(max(at(line, t) for line in lines) for t in candidates)
        optimal = domain
        for line in lines:
            optimal = clip(optimal, tuple(v - minimum for v in line))
        start, end = optimal
        for t in {start, end, (start + end) / 2}:
            offsets = least_offsets(minimum, [at(v, t) for v in lows], [at(v, t) for v in highs])
            attained = clearances is None or all(v < c for v, c in zip(offsets, clearances, strict=True))
            yield minimum, not attained, at((left, right), t), offsets


def report(witness, clearance, observed, spans):
    radius, open_boundary, energy, offsets = witness
    corrected = [(a + shift, b + shift) for (a, b), n, x, y in zip(
        observed, spans, offsets[:-1], offsets[1:], strict=True) for shift in [(y - x) / n]]
    return {"radius_mm": radius, "attained": not open_boundary, "energy_J_m2": energy,
            "frame_offsets_mm": offsets, "corrected_rate_bounds_mm_per_cycle": corrected,
            "remaining_edge_clearance_mm": [c - v for c, v in zip(clearance, offsets, strict=True)]}


def best(cells, observed, spans, clearances, *, guard):
    witness = min(cell_minima(cells, observed, spans, clearances if guard else None))
    return report(witness, clearances, observed, spans)


def fixed_drift(rate, energy, observed, spans, clearances, *, guard):
    differences = [n * rate for n in spans]
    lines = [(x, x) for x in differences]
    radius = max(line[0] for line in radius_lines(lines, lines, clearances if guard else None))
    offsets = least_offsets(radius, differences, differences)
    open_boundary = guard and any(v >= c for v, c in zip(offsets, clearances, strict=True))
    return report((radius, open_boundary, energy, offsets), clearances, observed, spans)
