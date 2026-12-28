"""Exact reference clock support and affine interpolation."""

from bisect import bisect_left
from fractions import Fraction as Q


def bounded_power(ratio, exponent, scale):
    """Bracket a positive rational power by integer comparison on a fixed grid."""
    if ratio <= 0 or exponent <= 0 or scale <= 0:
        raise ValueError("positive power domain and scale")
    target = ratio ** exponent.numerator
    n, d, degree = target.numerator, target.denominator, exponent.denominator
    scaled_numerator = n * scale**degree
    low, high = 0, scale
    while high**degree * d < scaled_numerator:
        high *= 2
    while high - low > 1:
        middle = (low + high) // 2
        if middle**degree * d <= scaled_numerator:
            low = middle
        else:
            high = middle
    if high**degree * d == scaled_numerator:
        low = high
    if low**degree * d == scaled_numerator:
        high = low
    return Q(low, scale), Q(high, scale)


def bracket(keys, value):
    i = bisect_left(keys, value)
    if not keys[0] <= value <= keys[-1]:
        raise ValueError("inside observed support")
    if keys[i] == value:
        return i, i, Q(0)
    return i - 1, i, Q(value - keys[i - 1]) / (keys[i] - keys[i - 1])


def origin_cycle(cycles, centers, reading):
    i, j, weight = bracket(centers, reading)
    return cycles[i] + weight * (cycles[j] - cycles[i])


def profile_at(profiles, cycles, cycle):
    i, j, weight = bracket(cycles, cycle)
    if i == j:
        return [(profiles[i], Q(1))]
    return [(profiles[i], 1 - weight), (profiles[j], weight)]


def mean(terms):
    return sum(profile.width_mean * w for profile, w in terms)


def combine(terms, points, values):
    return [sum(weight * values[profile.curve][index] for profile, weight in terms)
            for index in range(len(points))]
