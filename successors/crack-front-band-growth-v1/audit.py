"""Rebuild band integrals and independently solve the other shift projection."""

from bisect import bisect_left, bisect_right
from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction as Q
import json
import sys

from run import HERE, admit, digest, marker, read, require, verify


def read_profile(path, header):
    with path.open(encoding="ascii", newline="") as stream:
        rows = csv.reader(stream)
        if header:
            require(next(rows) == ["Crack Extension [mm]", "Y-coordinate [mm]"], "camera columns")
        y, h = zip(*((Q(Decimal(position)), Q(Decimal(extension))) for extension, position in rows))
    return y, h


def evaluator(y, h, edges, radius):
    require(y[0] <= edges[0] - radius and y[-1] >= edges[-1] + radius, "actual support")
    total = [Q(0)]
    for i in range(1, len(y)):
        total.append(total[-1] + (y[i] - y[i - 1]) * (h[i] + h[i - 1]) / 2)

    def integral_to(x):
        i = bisect_left(y, x)
        if y[i] == x:
            return total[i]
        span = y[i] - y[i - 1]
        distance = x - y[i - 1]
        return total[i - 1] + h[i - 1] * distance + (h[i] - h[i - 1]) * distance**2 / (2 * span)

    def contrast(t):
        a, b, c, d = (integral_to(x + t) for x in edges)
        return (b - a) + (d - c) - (c - b)

    breaks = sorted({p - x for p in y for x in edges if -radius < p - x < radius})
    return contrast, breaks, integral_to(edges[-1]) - integral_to(edges[0])


def extrema_samples(value, knots):
    points = [(x, value(x)) for x in knots]
    extra = []
    for (lo, first), (hi, last) in zip(points, points[1:]):
        middle = value((hi + lo) / 2)
        square = 2 * (first + last - 2 * middle)
        linear = last - first - square
        if square:
            phase = -linear / (2 * square)
            if 0 < phase < 1:
                extra.append((lo + (hi - lo) * phase, first + phase * (linear + phase * square)))
    return sorted(points + extra)


def exact_range(early, late, radius, drift):
    g, early_breaks, _ = early
    h, late_breaks, _ = late
    grid0 = sorted({-radius, radius, *(x for x in early_breaks if abs(x) < radius)})
    grid1 = sorted({-radius, radius, *(x for x in late_breaks if abs(x) < radius)})
    fixed_late = extrema_samples(h, grid1)
    late_shifts = [shift for shift, _ in fixed_late]
    late_values = [value for _, value in fixed_late]
    lower, upper = [], []
    for x, first in extrema_samples(g, grid0):
        lo, hi = max(-radius, x - drift), min(radius, x + drift)
        left, right = bisect_left(late_shifts, lo), bisect_right(late_shifts, hi)
        values = late_values[left:right] + [h(lo), h(hi)]
        lower.append(min(values) - first)
        upper.append(max(values) - first)
    for lag in {-drift, drift}:
        lo, hi = max(-radius, -radius - lag), min(radius, radius - lag)
        knots = sorted({lo, hi, *(x for x in late_breaks if lo < x < hi),
                        *(x - lag for x in early_breaks if lo < x - lag < hi)})
        values = [v for _, v in extrema_samples(lambda t: h(t) - g(t + lag), knots)]
        lower.append(min(values))
        upper.append(max(values))
    return min(lower), max(upper)


def audit(plan, pin):
    verify(plan, pin)
    _, source, roster = admit(plan)
    result_path = HERE / "results/study.json"
    result = read(result_path)
    require((HERE / "results/first-attempt.json").read_bytes() == marker(plan, pin), "first capture marker")
    require(result["freeze_sha256"] == pin and result["study"] == plan["study"] and
            result["endpoint_fields"] == ["contrast_mm2", "earlier_shift_mm", "later_shift_mm"], "pinned result")
    require(result["specimens"].keys() == roster.keys(), "whole specimen roster")
    edges = tuple(map(Q, plan["band_edges_mm"]))
    arms = {tag: (Q(arm["radius_mm"]), Q(arm["drift_mm"])) for tag, arm in plan["shift_arms"].items()}
    radius_max = max(radius for radius, _ in arms.values())
    require(2 * (edges[1] - edges[2]) == edges[0] - edges[3], "zero zeroth signed moment")
    require(2 * (edges[1]**2 - edges[2]**2) == edges[0]**2 - edges[3]**2, "zero first signed moment")
    checks, witnesses, count = 0, 0, 0
    for name, checkpoints in roster.items():
        cycles = sorted(checkpoints)
        functions = {}
        for cycle in cycles:
            y, h = read_profile(checkpoints[cycle], name == "DEM_02")
            count += len(y)
            functions[cycle] = evaluator(y, h, edges, radius_max)
        saved = result["specimens"][name]
        pairs = [*zip(cycles, cycles[1:]), (cycles[0], cycles[-1])]
        tally = {tag: Counter() for tag in arms}
        for index, ((c0, c1), row) in enumerate(zip(pairs, saved["pairs"], strict=True)):
            require(row["cycles"] == [c0, c1] and row["shift_arms"].keys() == arms.keys(), "complete pair arms")
            early, late = functions[c0], functions[c1]
            require(Q(row["nominal_total_growth_mm2"]) == late[2] - early[2], "independent nominal total")
            for arm, (radius, drift) in arms.items():
                lower, upper = exact_range(early, late, radius, drift)
                interval = row["shift_arms"][arm]
                for label, target in (("lower", lower), ("upper", upper)):
                    value, x, y = map(Q, interval[label])
                    require(abs(x) <= radius and abs(y) <= radius and abs(y - x) <= drift, "feasible witness")
                    require(value == target == late[0](y) - early[0](x), "sharp contrast endpoint")
                    witnesses += 1
                sign = "outer" if lower > 0 else "center" if upper < 0 else "unresolved"
                require(interval["sign"] == sign, "true contrast sign")
                if index < len(pairs) - 1:
                    tally[arm][sign] += 1
                checks += 1
        require(saved["adjacent_sign_counts"] == tally, "consistent specimen tally")
    require(count == result["source_samples"] == source["expected_source_rows"], "entire source decode")
    return {"status": "PASS", "exact_intervals": checks, "exact_endpoint_witnesses": witnesses,
            "rows": count, "result_sha256": digest(result_path)}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -B audit.py <freeze-sha256>")
    print(json.dumps(audit(read(HERE / "protocol.json"), sys.argv[1])))
