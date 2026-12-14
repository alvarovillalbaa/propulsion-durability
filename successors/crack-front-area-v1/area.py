"""Integrate the sharp area limits of a directional front tube."""

from fractions import Fraction as Q
from itertools import pairwise


def centers(width, count):
    return tuple(width * Q(2 * i + 1, 2 * count) for i in range(count))


def sharp_width(sites, width, rise, fall, diameter, error):
    edge = sites[0] ** 2 + (width - sites[-1]) ** 2
    interior = sum((b - a) ** 2 for a, b in pairwise(sites)) / Q(2)
    return 2 * (diameter + error) * width + (rise + fall) / Q(2) * (edge + interior)


def cone_integral(sites, values, width, slope):
    """Integrate the minimum of all upper cones by splitting each probe gap."""
    total = Q(0)
    for i, (a, b) in enumerate(pairwise((Q(0), *sites, width))):
        left = min((v - slope * x for x, v in zip(sites[:i], values[:i])), default=None)
        right = min((v + slope * x for x, v in zip(sites[i:], values[i:])), default=None)
        if left is None:
            total += (right - slope * (a + b) / 2) * (b - a)
        elif right is None:
            total += (left + slope * (a + b) / 2) * (b - a)
        elif slope == 0:
            total += min(left, right) * (b - a)
        else:
            pivot = min(b, max(a, (right - left) / (2 * slope)))
            total += (left + slope * (a + pivot) / 2) * (pivot - a)
            total += (right - slope * (pivot + b) / 2) * (b - pivot)
    return total


def area_interval(sites, readings, width, rise, fall, diameter, error):
    tilt, slope = (rise - fall) / Q(2), (rise + fall) / Q(2)
    values = tuple(v - tilt * x for x, v in zip(sites, readings, strict=True))
    for i, (a, u) in enumerate(zip(sites, values)):
        if any(abs(v - u) > slope * (b - a) + diameter + 2 * error
               for b, v in zip(sites[i + 1:], values[i + 1:])):
            return None
    shift = tilt * width ** 2 / 2
    offset = (diameter + error) * width
    return (shift - offset - cone_integral(sites, tuple(-v for v in values), width, slope),
            shift + offset + cone_integral(sites, values, width, slope))


def required_diameter(curve, rise, fall):
    """Pairwise directed defect at source knots, retaining only prefix extrema."""
    minimum_rise = minimum_fall = None
    defect = Q(0)
    for x, y in zip(curve.positions, curve.extension, strict=True):
        u, v = y - rise * x, -y - fall * x
        if minimum_rise is not None:
            defect = max(defect, u - minimum_rise, v - minimum_fall)
        minimum_rise = u if minimum_rise is None else min(u, minimum_rise)
        minimum_fall = v if minimum_fall is None else min(v, minimum_fall)
    return defect
