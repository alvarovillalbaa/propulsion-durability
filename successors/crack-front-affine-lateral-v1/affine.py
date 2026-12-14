"""Enclose minimum axial drift over constant-rate lateral paths."""

from fractions import Fraction as Q
from heapq import heappop, heappush

from graph import solve_pivots


def projection(box, radius):
    left, right, lower, upper = box
    high_offset = min(right, radius - lower)
    if high_offset < left:
        return None
    high_travel = min(upper, radius - high_offset)
    return (left, lower), (high_offset, high_travel)


def split(box):
    left, right, lower, upper = box
    if right - left >= upper - lower:
        mid = (left + right) / 2
        return (left, mid, lower, upper), (mid, right, lower, upper)
    mid = (lower + upper) / 2
    return (left, right, lower, mid), (left, right, mid, upper)


def midpoint(box, radius):
    left, right, lower, upper = box
    travel = (lower + min(upper, radius - left)) / 2
    return (left + min(right, radius - travel)) / 2, travel


def shifts(point, fractions):
    offset, travel = point
    return [offset + travel * t for t in fractions]


class Inverse:
    def __init__(self, projected, positions, fractions, coefficient, bow, radius):
        self.projected = projected
        self.positions = positions
        self.fractions = fractions
        self.coefficient = coefficient
        self.bow = bow
        self.radius = radius

    def graph(self, intervals):
        return solve_pivots(intervals, self.positions, self.coefficient, self.bow, rate=Q(0))

    def cover(self, box):
        corners = projection(box, self.radius)
        if corners is None:
            return {"status": "outside", "lower": None}
        low, high = (shifts(corner, self.fractions) for corner in corners)
        extrema = [front.extrema(a, b) for front, a, b in zip(self.projected, low, high, strict=True)]
        solution = self.graph([(a[0], b[0]) for a, b in extrema])
        return {"status": "bounded", "lower": solution["minimum"], "pivots": [
            {"minimum": row["minimum"], "cycle": row["cycle"]} for row in solution["pivots"]]}

    def witness(self, point):
        values = [front.contrast.at(s) for front, s in zip(self.projected, shifts(point, self.fractions), strict=True)]
        solution = self.graph([(v, v) for v in values])
        pivot = solution["attaining_pivot"]
        if pivot is None:
            return None
        history = solution["pivots"][pivot]
        return {"offset_travel_mm": point, "pivot": pivot, "drift": solution["minimum"],
                "corrected_contrast_mm2": history["contrast_mm2"], "bow_contribution_mm2": history["bow_contribution_mm2"]}


def enclose(inverse, travel_cap, seed, tolerance, budget):
    root = (-inverse.radius, inverse.radius, Q(0), travel_cap)
    winner = inverse.witness((seed, Q(0)))
    if winner is None:
        raise ValueError("Parent shared-shift witness must remain feasible")
    leaves, heap = {}, []

    def visit(path, box):
        nonlocal winner
        leaf = inverse.cover(box)
        leaves[path] = leaf
        lower = leaf["lower"]
        if lower is None:
            return
        heappush(heap, (lower, path, box))
        if lower < winner["drift"]:
            point = inverse.witness(midpoint(box, inverse.radius))
            if point is not None and point["drift"] < winner["drift"]:
                winner = point

    visit("", root)
    count = 0
    while winner["drift"] - heap[0][0] > tolerance and count < budget:
        _, path, box = heappop(heap)
        del leaves[path]
        for side, child in enumerate(split(box)):
            visit(path + str(side), child)
        count += 1
    lower, upper = heap[0][0], winner["drift"]
    if lower > upper:
        raise ValueError("Rectangle cover exceeds its feasible witness")
    return {"lower": lower, "upper": upper, "within_tolerance": upper - lower <= tolerance,
            "splits": count, "witness": winner, "cover": leaves}
