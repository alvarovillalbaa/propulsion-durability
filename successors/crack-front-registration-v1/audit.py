"""Independently bound advance by clipping each active ceiling's polygon."""

from fractions import Fraction as Q
from itertools import pairwise, product
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def clip(vertices, bound):
    """Keep the part of an ordered polygon on which the affine bound is nonpositive."""
    if not vertices:
        return []
    output = []
    for i, end in enumerate(vertices):
        start = vertices[i - 1]
        left, right = bound(*start), bound(*end)
        if (left > 0) != (right > 0):
            proportion = left / (left - right)
            output.append(tuple(a + proportion * (b - a) for a, b in zip(start, end, strict=True)))
        if right <= 0:
            output.append(end)
    return list(dict.fromkeys(output))


def surface(lines, rectangle):
    optimum, vertices = None, 0
    for constant, da, dx in lines:
        region = rectangle
        for c, h, k in lines:
            region = clip(region, lambda a, x: constant - c + (da - h) * a + (dx - k) * x)
        for a, x in region:
            value = constant + da * a + dx * x
            if optimum is None or value > optimum:
                optimum = value
            vertices += 1
    return optimum, vertices


def admitted_tilts(readings, sites, span, p, m, margin, cap):
    points = [(-cap, Q(0)), (cap, Q(0))]
    for i, j in product(range(len(sites)), repeat=2):
        distance = sites[j] - sites[i]
        ceiling = margin + max(p * distance, -m * distance)
        points = clip(points, lambda tilt, _: readings[j] - readings[i] - tilt * distance / span - ceiling)
    return (min(a for a, _ in points), max(a for a, _ in points)) if points else None


def spatial_max(sites, span, p, m, upper, lower, tilt):
    candidates, visits = [], 0
    for lo, hi in pairwise((Q(0), *sites, span)):
        top_lines = []
        for y, position in zip(upper, sites, strict=True):
            if position <= lo:
                top_lines.append((y - p * position, Q(1, 2) - position / span, p))
            else:
                top_lines.append((y + m * position, Q(1, 2) - position / span, -m))
        readings = [(y, Q(1, 2) - x / span) for x, y in zip(sites, lower, strict=True)] if lower else [(0, 0)]
        lines = [(a - c, b - d, slope) for (a, b, slope), (c, d) in product(top_lines, readings)]
        left, right = tilt
        best, count = surface(lines, [(left, lo), (right, lo), (right, hi), (left, hi)])
        candidates.append(best)
        visits += count
    return max(candidates), visits


def check_pair(plan, fold, earlier, later, row):
    width, offset, tilt, local = [Q(plan[k]) for k in (
        "transverse_span_mm", "offset_mm", "edge_to_edge_tilt_mm", "local_error_mm")]
    p, m, t = [Q(fold[k]) for k in ("rise_mm_per_mm", "fall_mm_per_mm", "tube_diameter_mm")]
    sites = list(map(Q, fold["sites_mm"]))
    before, after = [list(map(Q, record["readings_mm"])) for record in (earlier, later)]
    domains = [admitted_tilts(readings, sites, width, p, m, t + 2 * local, tilt) for readings in (before, after)]
    reported = row["tilt_domains_mm"]
    for key, interval in zip(("early_tilt_mm", "late_tilt_mm"), domains, strict=True):
        a, b = map(Q, reported[key])
        assert (a, b) == interval if interval else a > b
    expected = {arm: None for arm in row["difference_mm"]}
    count = 0
    if earlier["status"] == later["status"] == "bounded":
        expected["independent_probes"] = (Q(later["lower_mm"]) - Q(earlier["upper_mm"]),
                                          Q(later["upper_mm"]) - Q(earlier["lower_mm"]))
    if all(domains):
        extrema = []
        for values, (a, b) in zip((before, after), domains, strict=True):
            top, visits = spatial_max(sites, width, p, m, values, [], (a, b))
            negative = [(-v, x / width - Q(1, 2), Q(0)) for x, v in zip(sites, values, strict=True)]
            floor, ends = surface(negative, [(a, Q(0)), (b, Q(0))])
            extrema.append((-floor - local, top + t + local))
            count += visits + ends
        (l0, h0), (l1, h1) = extrema
        expected["affine_free"] = (l1 - h0 - 2 * offset, h1 - l0 + 2 * offset)
        expected["shared_offset"] = (l1 - h0, h1 - l0)
        joint = max(r[0] for r in domains), min(r[1] for r in domains)
        assert joint == tuple(map(Q, reported["shared_tilt_mm"]))
        if joint[0] <= joint[1]:
            negative, first = spatial_max(sites, width, p, m, before, after, joint)
            positive, last = spatial_max(sites, width, p, m, after, before, joint)
            expected["shared_offset_and_tilt"] = (-negative - t - 2 * local, positive + t + 2 * local)
            count += first + last
    for arm, expected_interval in expected.items():
        recorded = row["difference_mm"][arm]
        assert expected_interval == (None if recorded is None else tuple(map(Q, recorded)))
    assert Q(row["archived_change_mm"]) == Q(later["peak_mm"]) - Q(earlier["peak_mm"])
    return count


def main():
    def read(path):
        return json.loads(path.read_bytes())

    study = read(HERE / "results/study.json")
    source = read(HERE.with_name("crack-front-directional-v1") / "results/study.json")
    plan = read(HERE / "protocol.json")
    visited, pairs = 0, 0
    for name, outcome in study["folds"].items():
        fold = source["folds"][name]
        rows = fold["by_axial_error"][plan["absolute_probe_error_mm"]]["cases"]
        for (before, after), record in zip(pairwise(rows), outcome["rows"], strict=True):
            assert record["earlier"] == before["target"] and record["later"] == after["target"]
            visited += check_pair(plan, fold, before, after, record)
            pairs += 1
    assert pairs == 13
    print(json.dumps({"status": "PASS", "pair_roles": pairs, "interval_arms_checked": pairs * 4,
                      "active_region_vertices_evaluated": visited}))


if __name__ == "__main__":
    main()
