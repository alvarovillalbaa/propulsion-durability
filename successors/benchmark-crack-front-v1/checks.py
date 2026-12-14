"""Separate Decimal-intake, interpolation, and signed-triangle checks."""

from decimal import Decimal
from fractions import Fraction as Q
from math import ceil, floor

from fronts import Curve, require


def reread(path, header):
    lines = path.read_bytes().decode("ascii").splitlines()
    if header:
        require(lines.pop(0) == "Crack Extension [mm],Y-coordinate [mm]", "published header")
    left, right = [], []
    for line in lines:
        extension, ordinate = (Decimal(v) for v in line.split(","))
        require(extension.is_finite() and ordinate.is_finite(), "finite source coordinate")
        left.append(Q(ordinate))
        right.append(Q(extension))
    return Curve(tuple(left), tuple(right))


def interpolate(curve, queries):
    result = []
    i = 0
    for t in queries:
        while i + 1 < len(curve.positions) and curve.positions[i + 1] < t:
            i += 1
        a, b = curve.positions[i:i + 2]
        x, y = curve.extension[i:i + 2]
        require(a <= t <= b, "independent in-domain interpolation")
        result.append(((b - t) * x + (t - a) * y) / (b - a))
    return result


def check_geometry(raw, trimmed, probes, saved):
    source = interpolate(raw, trimmed.positions)
    require(tuple(source) == trimmed.extension, "independently cropped coordinates")
    span = trimmed.positions[-1] - trimmed.positions[0]
    observed = interpolate(raw, [trimmed.positions[0] + f * span for f in probes])
    require(saved["probe_extensions_mm"] == observed, "same registered probes")
    segments = list(zip(trimmed.positions, trimmed.positions[1:]))
    centroids = interpolate(raw, [(a + b) / 2 for a, b in segments])
    area = sum((b - a) * value for (a, b), value in zip(segments, centroids, strict=True))
    require(saved["width_mean_mm"] == area / span, "midpoint integration of affine pieces")
    high, low = max(source), min(source)
    require(high == saved["leading_mm"] and low == saved["minimum_mm"]
            and high - saved["width_mean_mm"] == saved["leading_minus_mean_mm"]
            and high - observed[1] == saved["leading_minus_center_mm"]
            and high - max(observed) == saved["leading_minus_sparse_max_mm"], "independent leading differences")
    midpoint = saved["best_scalar_mm"]
    bound = saved["unavoidable_scalar_max_error_mm"]
    require(midpoint - low == high - midpoint == bound and bound * 2 == high - low,
            "attaining scalar minimax lower bound")


def check_errors(grid, residual, score, scale):
    sides = [0, 0]
    for left, right, a, b in zip(grid, grid[1:], residual, residual[1:]):
        width = right - left
        if min(a, b) < 0 < max(a, b):
            at_zero = left - a * width / (b - a)
            exact = (abs(a) * (at_zero - left) + abs(b) * (right - at_zero)) / 2
        else:
            exact = abs(a + b) * width / 2
        sides[0] += floor(scale * exact)
        sides[1] += ceil(scale * exact)
    answer = [Q(value, scale) / (grid[-1] - grid[0]) for value in sides]
    require(score["width_MAE_mm"] == answer and score["maximum_error_mm"] == max(map(abs, residual)),
            "independent segment-area and maximum score")


def check_comparison(previous, target, center, scale, record):
    merged = sorted(set(previous.positions + target.positions))
    p, t = (interpolate(curve, merged) for curve in (previous, target))
    origin, = interpolate(previous, [center])
    new, = interpolate(target, [center])
    displacement = new - origin
    require(record["alignment_shift_mm"] == displacement and record["center_mm"] == new
            and record["breakpoints"] == len(merged), "same two-point alignment and joint grid")
    check_errors(merged, [new - val for val in t], record["flat"], scale)
    check_errors(merged, [old + displacement - end for old, end in zip(p, t, strict=True)], record["shifted"], scale)
