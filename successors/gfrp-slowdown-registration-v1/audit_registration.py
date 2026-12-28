"""Audit the envelope with literal rows and direct window enumeration."""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
import sys

from run_registration import PARENT, admit, bind, comparisons, encode, need, recorded

sys.path.insert(0, str(PARENT))
from audit_spatial import literal_rows


def direct(curves, weights, r, edges, counts):
    low, high = edges[0], edges[-1]
    candidates = set(edges)
    for c in curves:
        for y in c.positions:
            if low <= y - r <= high:
                candidates.add(y - r)
            if low <= y + r <= high:
                candidates.add(y + r)
    weighted = [tuple(w * x for x in c.extension) for c, w in zip(curves, weights, strict=True)]
    records = {}
    for y in candidates:
        terms = []
        for c, w, w_values in zip(curves, weights, weighted, strict=True):
            left, right = max(c.positions[0], y - r), min(c.positions[-1], y + r)
            i, j = bisect_left(c.positions, left), bisect_right(c.positions, right)
            points = list(zip(w_values[i:j], c.positions[i:j], strict=True))
            points.extend((w * c.at(x), x) for x in (left, right))
            terms.append(min(points))
        records[y] = (sum(term[0] for term in terms), tuple(term[1] for term in terms))
    counts["event_coordinates_checked"] += len(records)
    counts["registration_radii_checked"] += 1
    return records


def verify_minimum(curves, weights, r, records, saved, lo, hi, counts):
    position = Q(saved["target_transverse_mm"])
    witness = tuple(map(Q, saved["source_transverse_mm"]))
    value = Q(saved["minimum_mm_per_cycle"])
    need(all(abs(p - position) <= r and c.positions[0] <= p <= c.positions[-1]
             for p, c in zip(witness, curves, strict=True)), "attaining shifts in observed support")
    need(sum(w * c.at(p) for w, c, p in zip(weights, curves, witness, strict=True)) == value
         and min((z, y, xs) for y, (z, xs) in records.items() if lo <= y <= hi) == (value, position, witness),
         "independent exact registration minimum")
    axial = Q(saved["axial_allowance_erasing_strict_slowdown_mm"])
    signed_shifts = [-axial if w > 0 else axial for w in weights]
    need(sum(w * a for w, a in zip(weights, signed_shifts, strict=True)) + value == min(Q(0), value),
         "attaining independent axial offsets")
    counts["minima_and_axial_witnesses_checked"] += 1
    return value


def audit(plan, files, previous, saved):
    counts = Counter()

    def reader(path):
        c = literal_rows(path)
        counts["literal_profiles_checked"] += 1
        counts["literal_rows_checked"] += len(c.positions)
        return c

    need(set(saved["specimens"]) == set(files), "unchanged specimen roster")
    for name, baseline, curves, weights, edges in comparisons(files, previous, reader):
        matched = [x for x in saved["specimens"][name] if x["cycles"] == baseline["cycles"]]
        need(len(matched) == 1 and len(saved["specimens"][name]) == 2, "exact comparison roster")
        item = matched[0]
        need(tuple(map(Q, item["region_edges_mm"])) == edges, "unchanged evaluated domain")
        bounds = item["bounds_by_radius_mm"]
        radii = list(map(Q, plan["lateral_radii_mm"]))
        need(set(bounds) == {str(r) for r in radii}, "all registered radius arms")
        nominal, terminal = None, None
        for r in radii:
            nodes = direct(curves, weights, r, edges, counts)
            common, strip = (
                verify_minimum(curves, weights, r, nodes, bounds[str(r)][region], lo, hi, counts)
                for region, lo, hi in (("common", edges[0], edges[-1]), ("strip", edges[1], edges[2]))
            )
            if not r:
                nominal = common
                for region, value in (("common", common), ("strip", strip)):
                    need(value == Q(baseline["earlier_minus_later_mm_per_cycle"][region]["minimum"]),
                         "same minima without transverse displacement")
            terminal = common
        result = item["transverse_only_crossing"]
        if terminal > 0:
            need(result["status"] == "beyond_range" and Q(result["tested_through_mm"]) == radii[-1], "range censoring")
        elif nominal <= 0:
            need(result["status"] == "at_zero" and list(map(Q, result["mm"])) == [0, 0], "zero-radius crossing")
        else:
            lo, hi = map(Q, result["mm"])
            need(result["status"] == "bracketed" and 0 <= lo < hi <= radii[-1]
                 and hi - lo <= Q(plan["crossing_bracket_width_mm"]), "registered crossing tolerance")
            values = []
            for r, record in zip((lo, hi), result["endpoint_certificates"], strict=True):
                nodes = direct(curves, weights, r, (edges[0], edges[-1]), counts)
                values.append(verify_minimum(curves, weights, r, nodes, record, edges[0], edges[-1], counts))
            need(values[0] > 0 >= values[1], "strict lower endpoint and attaining upper endpoint")
        counts["transverse_crossings_checked"] += 1
    return {"status": "PASS", **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, files, previous, freeze = bind()
    saved = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    need(saved["study"] == plan["study"] and saved["freeze_sha256"] == args.freeze_sha256, "matching study identity")
    print(encode(audit(plan, files, previous, saved) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
