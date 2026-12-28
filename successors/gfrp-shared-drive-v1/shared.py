"""Exact minimax axial offsets for independent frame chains at one energy."""

from fractions import Fraction as Q
from itertools import combinations
from typing import NamedTuple

from drive import at, clip
from offsets import difference_lines, least_offsets, radius_lines, report


class Chain(NamedTuple):
    observed: tuple[tuple[Q, Q], ...]
    spans: tuple[int, ...]
    clearances: tuple[Q, ...]


def region(lower, upper, groups):
    domain = (Q(0), Q(1))
    lines = {(Q(0), Q(0))}
    differences = {}
    for name, chain in groups.items():
        lows, highs = difference_lines(lower, upper, chain.observed, chain.spans)
        for lo, hi in zip(lows, highs, strict=True):
            domain = clip(domain, tuple(a - b for a, b in zip(lo, hi, strict=True)))
            if domain is None:
                return None
        differences[name] = lows, highs
        lines.update(radius_lines(lows, highs, chain.clearances))
    return domain, lines, differences


def minimum_on_cell(domain, lines):
    left, right = domain
    points = {left, right}
    for (a, b), (c, d) in combinations(lines, 2):
        slope = b - a - d + c
        if slope:
            root = (c - a) / slope
            if left < root < right:
                points.add(root)
    return min(max(at(v, t) for v in lines) for t in points)


def witnesses(cells, groups, radius=None):
    for g0, g1, lower, upper in cells:
        feasible = region(lower, upper, groups)
        if feasible is None:
            continue
        domain, lines, differences = feasible
        bound = minimum_on_cell(domain, lines) if radius is None else radius
        for line in lines:
            domain = clip(domain, tuple(v - bound for v in line))
            if domain is None:
                break
        if domain is None:
            continue
        lo, hi = domain
        for t in sorted({lo, (lo + hi) / 2, hi}):
            energy = at((g0, g1), t)
            chains = {}
            for name, (lows, highs) in differences.items():
                chain = groups[name]
                offsets = least_offsets(bound, [at(v, t) for v in lows], [at(v, t) for v in highs])
                strict = all(x < c for x, c in zip(offsets, chain.clearances, strict=True))
                chains[name] = report((bound, not strict, energy, offsets), chain.clearances, chain.observed, chain.spans)
            yield {"radius_mm": bound, "energy_J_m2": energy, "chains": chains,
                   "attained": all(r["attained"] for r in chains.values())}


def solve(cells, groups, radius=None):
    return min(witnesses(cells, groups, radius), default=None,
               key=lambda r: (r["radius_mm"], not r["attained"], r["energy_J_m2"]))


def compare(cells, groups):
    own = {name: solve(cells, {name: chain}) for name, chain in groups.items()}
    combined = None
    if all(card is not None for card in own.values()):
        radius = max(card["radius_mm"] for card in own.values())
        witnesses_at_radius = {name: solve(cells, {name: chain}, radius) for name, chain in groups.items()}
        combined = {"radius_mm": radius, "chains": {n: card["chains"][n] for n, card in witnesses_at_radius.items()},
                    "attained": all(card["attained"] for card in witnesses_at_radius.values())}
    return {"shared_energy": solve(cells, groups), "separate_energies": combined, "individual_minima": own}
