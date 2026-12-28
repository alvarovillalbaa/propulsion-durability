"""Rebuild area with literal source rows and independently painted open strips."""

from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import pairwise, product

from audit_optimal_intervals import compatible, paint, stored
from audit_optimal_sensitivity import training_boxes
from audit_program_transfer import literal_programme, raw_rows
from audit_separate_weights import dominance_region
from run_optimal_area import lower_key, need, summarize, upper_key


def independent_areas(ids, train, relations, factor):
    bad = training_boxes(train, relations, factor)
    queries = []
    for query in ids:
        lower = [(relations[s, query], n) for s, (_, n, _) in train.items() if (s, query) in relations]
        upper = [(relations[query, s], n * factor)
                 for s, (_, n, event) in train.items() if event and (query, s) in relations]
        queries.append((lower, upper))
    boxes = bad | {box for groups in queries for values in groups for box, _ in values}
    x, y = [sorted({Q(0), Q(1), *(v for box in boxes for v in box[k])}) for k in (0, 1)]
    xr, yr = [{edge: i for i, edge in enumerate(axis)} for axis in (x, y)]
    x_lengths = [b - a for a, b in pairwise(x)]

    def rectangle(box):
        (a, b), (c, d) = box
        return xr[a], xr[b] - 1, (1 << yr[d]) - (1 << yr[c])

    available = [(1 << (len(y) - 1)) - 1] * (len(x) - 1)
    for box in bad:
        left, right, y_bits = rectangle(box)
        for i in range(left, right + 1):
            available[i] &= ~y_bits

    @lru_cache(maxsize=2048)
    def length(mask):
        total = Q(0)
        while mask:
            low = mask & -mask
            left = low.bit_length() - 1
            end = ((mask + low) & ~(mask)).bit_length() - 1
            # Adding the low bit carries through its first contiguous run.
            total += y[end] - y[left]
            mask &= ~((1 << end) - 1)
        return total

    active = [(i, mask) for i, mask in enumerate(available) if mask]
    area = sum((x_lengths[i] * length(mask) for i, mask in active), Q(0))
    families = []
    for lower, upper in queries:
        lows = sorted(((*rectangle(box), n) for box, n in lower), key=lambda r: -r[-1])
        highs = sorted(((*rectangle(box), n) for box, n in upper), key=lambda r: r[-1])
        mass = defaultdict(Q)
        for i, legal in active:
            a, b = paint(lows, i, legal), paint(highs, i, legal)
            for (lo, ys), (hi, zs) in product(a.items(), b.items()):
                if ys & zs:
                    mass[lo, hi] += x_lengths[i] * length(ys & zs)
        need(sum(mass.values()) == area, "independently integrated mass conserves area")
        families.append(mass)
    return area, sum(m.bit_count() for _, m in active), families


def verify_ppm(stored_interval, exact):
    scaled = exact * 10**6
    lo, hi = stored_interval
    need(0 <= lo <= scaled <= hi <= 10**6 and scaled - lo < 1 and hi - scaled < 1,
         "tight directed ppm bounds")


def audit_row(row, old, mass, area, n, event, factor, tails):
    need(row["row"] == old["row"] and row["event"] == event == old["event"]
         and row["prior_finite"] == old["finite_for_all"] and row["prior_admits"] == old["envelope_admits"]
         and n == Q(old["cycles"]), "same labelled source row and prior comparator")
    if not area:
        need(not row["envelopes"] and not mass, "zero-area fold has no area-based interval")
        return 0
    need(len(mass) == row["positive_area_pair_count"]
         and len(old["single_fit_intervals"]) == row["legacy_pair_count"]
         and mass.keys() <= {stored(pair) for pair in old["single_fit_intervals"]},
         "only previously observed anchor pairs")
    labels = factor * n**2
    verify_ppm(row["two_sided_area_ppm"], sum(v for (lo, hi), v in mass.items() if lo is not None and hi is not None) / area)
    verify_ppm(row["compatible_area_ppm"], sum(v for pair, v in mass.items() if compatible(pair, labels, event)) / area)
    prior = stored(old["envelope"])
    need(len(row["envelopes"]) == len(tails), "all registered retained-area levels")
    for tail in tails:
        envelope = row["envelopes"][str(1 - 2 * tail)]
        lo, hi = stored(envelope["interval"])
        below = [w for (a, _), w in mass.items() if lower_key(a) < lower_key(lo)]
        above = [w for (_, b), w in mass.items() if upper_key(b) > upper_key(hi)]
        lo_tie = sum(w for (a, _), w in mass.items() if a == lo)
        hi_tie = sum(w for (_, b), w in mass.items() if b == hi)
        need(sum(below) <= tail * area < sum(below) + lo_tie and
             sum(above) <= tail * area < sum(above) + hi_tie, "both exact strict-tail cut points")
        inside = sum(w for (a, b), w in mass.items()
                     if lower_key(a) >= lower_key(lo) and upper_key(b) <= upper_key(hi))
        need(inside >= (1 - 2 * tail) * area, "registered minimum mass covers complete intervals")
        verify_ppm(envelope["enclosed_fit_area_ppm"], inside / area)
        finite = lo is not None and hi is not None
        ratio = (prior[1] * lo) / (prior[0] * hi) if finite and old["finite_for_all"] else None
        stored_ratio = envelope["legacy_width_over_new_width"]
        need((Q(stored_ratio) if stored_ratio is not None else None) == ratio
             and finite == envelope["finite"] and envelope["admits"] == compatible((lo, hi), labels, event),
             "independent score, interval width and stop handling")
    return len(mass)


def audit(inputs, sensitivity, previous, tails, result, marker):
    prior, original, source, _ = inputs
    zero = Q(original["axial_zero_band_MPa"])
    literal = raw_rows(source)
    need(all(result[k] == v for k, v in marker.items()) and result["coordinate"] == previous["coordinate"]
         and literal.keys() == result["folds"].keys(), "complete unchanged material and coordinate roles")
    rows_checked = stops_checked = programmes = cells_checked = pair_masses = 0
    for material, rows in literal.items():
        folds = result["folds"][material]
        groups = defaultdict(dict)
        for i, row in rows.items():
            groups[literal_programme(row[0], zero, prior)][i] = row
        need(groups.keys() == folds.keys(), "complete unchanged holdout programmes")
        relations = {(i, j): box for i, j in product(rows, repeat=2)
                     if (box := dominance_region(rows[i][0], rows[j][0], zero)) is not None}
        for name, held in groups.items():
            train = {i: row for i, row in rows.items() if i not in held}
            factor = Q(sensitivity["folds"][material][name]["factor_squared"])
            area, cells, families = independent_areas(held, train, relations, factor)
            record = folds[name]
            previous_rows = previous["folds"][material][name]["rows"]
            need(record["positive_area_cells"] == cells, "same number of positive area cells")
            verify_ppm(record["optimal_area_ppm_of_unit_square"], area)
            for (i, (_, n, event)), row, old, mass in zip(held.items(), record["rows"], previous_rows, families, strict=True):
                need(row["row"] == i, "unaltered original specimen order")
                pair_masses += audit_row(row, old, mass, area, n, event, factor, tails)
                rows_checked += 1
                stops_checked += not event
            cells_checked += cells
            programmes += 1
    need((rows_checked, stops_checked, programmes) == (300, 14, 23)
         and summarize(result["folds"], tails) == result["summary"], "complete independently checked scorecard")
    return {"status": "PASS", "source_tests_checked": rows_checked, "runouts_checked": stops_checked,
            "programmes_checked": programmes, "positive_area_cells_checked": cells_checked,
            "anchor_pair_masses_checked": pair_masses}
