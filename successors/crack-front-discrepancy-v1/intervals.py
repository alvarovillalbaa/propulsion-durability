"""Three-probe leading bounds with a discrepancy tube around the trend."""

from itertools import combinations, product


def interval(readings, sites, width, slope, radius, error, slope_bounds):
    allowed = radius + error
    distances = [x * slope for x in sites]
    excess = max(abs(a - b) - abs(x - y)
                 for (a, x), (b, y) in combinations(zip(readings, distances, strict=True), 2))
    if excess > 2 * allowed:
        return None
    if slope == 0:
        upper = min(readings) + allowed + radius
    else:
        result = slope_bounds(distances, readings, width * slope, allowed)
        if result["status"] != "bounded":
            raise ValueError("consistent Lipschitz measurements")
        upper = result["upper_mm"] + radius
    return max(readings) - error, upper, excess <= 2 * radius


def check_offsets(readings, sites, width, slope, radius, error, fit, oracle):
    coords = [x * slope for x in sites]
    high = width * slope
    admitted = oracle(coords, readings, high, radius + error)
    if fit is None:
        if admitted is not None:
            raise ValueError("independent contradiction check")
        return 0
    if admitted is None or admitted[1] + radius != fit[1]:
        raise ValueError("independent nominal maximum")
    lows, highs, total = [], [], 0
    for signs in product((-1, 1), repeat=len(sites)):
        total += 1
        values = [m + sign * error for m, sign in zip(readings, signs, strict=True)]
        bounds = oracle(coords, values, high, radius + error)
        if bounds is not None:
            lows.append(max(values) - error)
            highs.append(bounds[1] + radius)
    if min(highs) != fit[1] - error or max(lows) != fit[0] + error or (len(lows) == total) != fit[2]:
        raise ValueError("exact selected corners and worst-reading bounds")
    return total
