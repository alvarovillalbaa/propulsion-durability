"""Certificates for monotone extension on a common transverse span."""

from fractions import Fraction as Q
from itertools import combinations
from math import ceil, floor


def width_above(grid, differences, threshold, scale):
    """Enclose the width on which an affine difference strictly exceeds a threshold."""
    lower = upper = 0
    for left, right, first, last in zip(grid, grid[1:], differences, differences[1:]):
        low, high = sorted((first, last))
        if high <= threshold:
            continue
        length = right - left
        if low < threshold:
            length *= (high - threshold) / (high - low)
        lower += floor(length * scale)
        upper += ceil(length * scale)
    return [Q(lower, scale), Q(upper, scale)]


def translation_certificate(adjacent_drops):
    required = [Q(0)]
    for drop in adjacent_drops:
        required.append(max(Q(0), required[-1] + drop))
    total = max(required)
    radius = total / 2
    offsets = [value - radius for value in required]
    end = required.index(total)
    start = max(i for i in range(end + 1) if required[i] == 0)
    return radius, offsets, (start, end)


def local_witness(ordinates, radius):
    largest = list(ordinates[0])
    outputs = []
    for row in ordinates:
        largest = list(map(max, largest, row))
        outputs.append([value - radius for value in largest])
    return outputs


def scalar_radius(values):
    return max(Q(0), *(earlier - later for earlier, later in combinations(values, 2))) / 2
