"""Compare coordinate rows and test integer texture displacements."""

from fractions import Fraction as Q
from itertools import product
from statistics import median

from gray_png import need


def line_ranges(rows):
    result = []
    for row in rows:
        red = [i for i, color in enumerate(zip(row[::3], row[1::3], row[2::3], strict=True)) if color == (255, 0, 0)]
        need(red and len(red) == red[-1] - red[0] + 1, "single contiguous red run in every raster row")
        result.append([red[0], red[-1]])
    return result


def compare_line(front, red):
    y, extension = front
    need(len(y) == len(red) and y[0] == 0, "one transverse coordinate per row")
    scale = y[-1] / (len(red) - 1)
    positions = [Q(a + b, 2) for a, b in red]
    result = {}
    for label, x in (("forward", extension), ("reverse", extension[::-1])):
        origins = [p * scale - q for p, q in zip(positions, x, strict=True)]
        origin = median(origins)
        result[label] = {"median_origin_mm": origin, "worst_axial_residual_mm": max(abs(d - origin) for d in origins)}
    return {"red_runs_px": red, "row_scale_mm": scale,
            "worst_transverse_grid_residual_mm": max(abs(v - i * scale) for i, v in enumerate(y)), **result}


def luminance(rows, coordinates, tolerance):
    xs, ys = zip(*coordinates, strict=True)
    x0, x1 = min(xs) - tolerance[0], max(xs) + tolerance[0] + 1
    y0, y1 = min(ys) - tolerance[1], max(ys) + tolerance[1] + 1
    need(0 <= x0 < x1 <= len(rows[0]) // 3 and 0 <= y0 < y1 <= len(rows), "texture search lies inside raster")
    for row in rows[y0:y1]:
        tile = row[3 * x0:3 * x1]
        need(tile[::3] == tile[1::3] == tile[2::3], "texture window excludes colored overlays")
    return tuple(r[::3] for r in rows)


def correlation(covariance, variation_a, variation_b):
    if covariance <= 0 or min(variation_a, variation_b) <= 0:
        return Q(0)
    return Q(covariance * covariance, variation_a * variation_b)


def search_scores(before, after, points, radius):
    n = len(points)
    a = [before[y][x] for x, y in points]
    total_a, square_a = sum(a), sum(v * v for v in a)
    variation_a = n * square_a - total_a * total_a
    scores = {}
    for dx, dy in product(range(-radius[0], radius[0] + 1), range(-radius[1], radius[1] + 1)):
        b = [after[y + dy][x + dx] for x, y in points]
        total_b = sum(b)
        variation_b = n * sum(v * v for v in b) - total_b * total_b
        covariance = n * sum(u * v for u, v in zip(a, b, strict=True)) - total_a * total_b
        scores[dx, dy] = correlation(covariance, variation_a, variation_b)
    return scores


def match(before, after, center, offset, plan):
    r = plan["sample_radius_px"]
    deltas = range(-r, r + 1, plan["sample_step_px"])
    points = [(center[0] + offset[0] + a, center[1] + offset[1] + b) for a, b in product(deltas, repeat=2)]
    bounds = plan["search_radius_xy_px"]
    a, b = tuple(luminance(raster, points, bounds) for raster in (before, after))
    scores = search_scores(a, b, points, bounds)
    best = max(scores.values())
    minimum = max(Q(plan["minimum_positive_correlation_squared"]), best - Q(plan["near_best_correlation_squared_gap"]))
    return {"center_xy_px": list(center), "lattice_offset_xy_px": offset, "maximum_correlation_squared": best,
            "maximizers_xy_px": [list(s) for s, v in scores.items() if v == best],
            "retained_xy_px": [list(s) for s, v in scores.items() if v >= minimum]}
