"""Verify the complete weight square and the withheld forecasts independently."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product

from audit_mean_weight import check_forecasts
from audit_program_transfer import literal_programme, raw_rows
from run_mean_weight import need
from run_separate_weights import summarize


def dominance_region(a, b, zero):
    sm, tm, sa, ta = a
    vm, wm, va, wa = b
    axial_a = abs(sa) if abs(sa) > zero else 0
    axial_b = abs(va) if abs(va) > zero else 0
    intercepts = (axial_a-axial_b, ta-wa)
    spans = []
    for level, slope in zip(intercepts, (sm-vm, tm-wm), strict=True):
        endpoints = {Q(0), Q(1)}
        if slope and 0 <= -level/slope <= 1:
            endpoints.add(-level/slope)
        accepted = [x for x in sorted(endpoints) if level + slope*x >= 0]
        if not accepted:
            return None
        spans.append((accepted[0], accepted[-1]))
    return tuple(spans)


def allowed_rectangles(rectangles):
    # Even indices are exact knots and odd indices are the open gaps. A
    # closed adverse rectangle blocks all corresponding bits, endpoints included.
    axes = [sorted({Q(0), Q(1), *(edge for rectangle in rectangles for edge in rectangle[i])}) for i in (0, 1)]
    xs, ys = axes
    xi, yi = ({value: 2*j for j, value in enumerate(edges)} for edges in axes)
    hits = [0] * (2*len(xs)-1)
    y_count = 2*len(ys)-1
    for (a, b), (c, d) in rectangles:
        yl, yr = yi[c], yi[d]
        mask = ((1 << (yr-yl+1))-1) << yl
        for i in range(xi[a], xi[b]+1):
            hits[i] |= mask

    for i, blocked in enumerate(hits):
        x = (xs[i//2], xs[(i+1)//2], i%2 == 0, i%2 == 0)
        j = 0
        while j < y_count:
            if blocked & (1 << j):
                j += 1
                continue
            lo = j
            while j < y_count and not blocked & (1 << j):
                j += 1
            hi = j-1
            yield x, (ys[lo//2], ys[(hi+1)//2], lo%2 == 0, hi%2 == 0)


def literal_point(stress, zero, weights):
    sm, tm, sa, ta = stress
    return (abs(sa) if abs(sa) > zero else 0)+weights[0]*sm, ta+weights[1]*tm


def fit_proof(entry, train, outcome, relations, zero, counts):
    ko, kn = (Q(entry["roles"][arm]["factor_squared"]) for arm in ("common", "separate"))
    base = Q(outcome["recipient_weight"])
    weights = tuple(map(Q, entry["weights"]))
    need(len(weights) == 2 and all(0 <= w <= 1 for w in weights) and 1 <= kn <= ko
         and entry["roles"]["common"] == outcome["roles"]["recipient"]
         and Q(entry["common_weight"]) == base, "same archived comparator and feasible weight domain")
    contrasts = [(relations[i, j], a/b) for (i, (_, a, _)), (j, (_, b, event)) in product(train.items(), repeat=2)
                 if event and a > b and (i, j) in relations]
    if kn > 1:
        lower = {box for box, ratio in contrasts if ratio >= kn}
        need(next(allowed_rectangles(lower), None) is None, "no coefficient pair attains a smaller factor")
        counts["square_exclusion_proofs"] += 1
    if kn == ko:
        need(weights == (base, base) and entry["optimal_box"] is None, "retain the common optimum on equality")
    else:
        feasible = list(allowed_rectangles({box for box, ratio in contrasts if ratio > kn}))
        need(bool(feasible), "nonempty admissible square at optimum")

        def rank(rectangle):
            (x0, x1, _, _), (y0, y1, _, _) = rectangle
            dx, dy = x1-x0, y1-y0
            return -dx*dy, -dx-dy, x0, y0

        selected = min(feasible, key=rank)
        reported = tuple((Q(a), Q(b), l, r) for a, b, l, r in entry["optimal_box"])
        need(reported == selected and weights == tuple((a+b)/2 for a, b, _, _ in selected),
             "prespecified largest-cell optimum and its attaining midpoint")
        counts["optimal_cells_checked"] += len(feasible)
    points = {i: literal_point(stress, zero, weights) for i, (stress, _, _) in train.items()}
    exact = max((a/b for (i, (_, a, _)), (j, (_, b, failed)) in product(train.items(), repeat=2)
                 if failed and points[i][0] >= points[j][0] and points[i][1] >= points[j][1]), default=Q(1))
    need(kn == max(Q(1), exact), "direct stress comparison attains the claimed factor")
    counts["training_optima_checked"] += 1
    return weights, base


def audit(prior, original, source, archived, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()), "same frozen result")
    literal = raw_rows(source)
    zero = Q(original["axial_zero_band_MPa"])
    need(literal.keys() == saved["folds"].keys(), "complete materials")
    counts = Counter()
    for material, rows in literal.items():
        groups = defaultdict(dict)
        for i, row in rows.items():
            groups[literal_programme(row[0], zero, prior)][i] = row
        need(groups.keys() == saved["folds"][material].keys(), "same full loading programmes")
        relations = {(i, j): box for i, j in product(rows, repeat=2)
                     if (box := dominance_region(rows[i][0], rows[j][0], zero)) is not None}
        counts["literal_source_rows"] += len(rows)
        counts["literal_runouts"] += sum(not row[2] for row in rows.values())
        directions = Counter()
        for programme, held in groups.items():
            train = {i: row for i, row in rows.items() if i not in held}
            entry = saved["folds"][material][programme]
            past = archived["folds"][material][programme]
            separate, base = fit_proof(entry, train, past, relations, zero, counts)
            for arm, weights in (("common", (base, base)), ("separate", separate)):
                points = {i: literal_point(stress, zero, weights) for i, (stress, _, _) in rows.items()}
                active = {(i, j): (Q(0), Q(0)) for i, j in product(points, repeat=2)
                          if (i in held or j in held) and points[i][0] >= points[j][0] and points[i][1] >= points[j][1]}
                card = entry["roles"][arm]
                check_forecasts(held, train, active, Q(card["factor_squared"]), Q(0), card, counts)
            for old, new in zip(entry["roles"]["common"]["heldouts"], entry["roles"]["separate"]["heldouts"], strict=True):
                if old["event"] and old["support"] == new["support"] == "two_sided":
                    a = Q(entry["roles"]["common"]["factor_squared"])*Q(old["upper_anchor"][1])*Q(new["lower_anchor"][1])
                    b = Q(entry["roles"]["separate"]["factor_squared"])*Q(new["upper_anchor"][1])*Q(old["lower_anchor"][1])
                    directions["narrower" if b < a else "wider" if a < b else "equal_width"] += 1
                    counts["paired_widths_checked"] += 1
        paired = saved["summary"][material]["matched"]
        need(all(paired[k] == directions[k] for k in ("narrower", "wider", "equal_width")), "literal paired width directions")
        need(saved["summary"][material] == summarize({material: saved["folds"][material]})[material],
             "summary agrees with verified life bounds")
    need(counts["literal_source_rows"] == 300 and counts["literal_runouts"] == 14
         and counts["training_optima_checked"] == 23 and counts["test_forecasts_checked"] == 600,
         "complete study census")
    return {"status": "PASS", "counts": counts}
