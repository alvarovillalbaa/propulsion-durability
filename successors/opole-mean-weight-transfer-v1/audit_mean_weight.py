"""Rebuild workbook rows and verify the full continuum of optimal weights."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import pairwise, product

from run_mean_weight import comparison, fit, need, tally
from audit_program_transfer import literal_programme, raw_rows


def literal_relation(a, b, zero, domain):
    sm, tm, sa, ta = a
    vm, wm, va, wa = b
    axial = (abs(sa) if abs(sa) > zero else 0)-(abs(va) if abs(va) > zero else 0)
    intercepts = (axial, ta-wa)
    slopes = (sm-vm, tm-wm)
    knots = set(domain)
    for level, slope in zip(intercepts, slopes, strict=True):
        if slope:
            at = -Q(level)/slope
            if domain[0] <= at <= domain[1]:
                knots.add(at)
    admitted = [x for x in sorted(knots) if all(level+x*slope >= 0 for level, slope in zip(intercepts, slopes, strict=True))]
    return (admitted[0], admitted[-1]) if admitted else None


def allowed_cells(closed, domain):
    starts, ends = Counter(a for a, _ in closed), Counter(b for _, b in closed)
    knots = sorted(set(domain) | starts.keys() | ends.keys())
    covered = 0
    admitted = []

    def append(a, b, lower, upper):
        if admitted and admitted[-1][1] == a and (admitted[-1][3] or lower):
            prev, _, outer, _ = admitted.pop()
            admitted.append((prev, b, outer, upper))
        else:
            admitted.append((a, b, lower, upper))

    for index, x in enumerate(knots):
        covered += starts[x]
        if covered == 0:
            append(x, x, True, True)
        covered -= ends[x]
        if covered == 0 and index+1 < len(knots):
            append(x, knots[index+1], False, False)
    need(covered == 0, "literal sweep closes all finite intervals")
    return admitted


def active(relations, i, j, weight):
    pair = relations.get((i, j))
    return pair is not None and pair[0] <= weight <= pair[1]


def checked_ranges(relations, train, fit_record, domain):
    contrast = [(relations[i, j], a/b) for (i, (_, a, _)), (j, (_, b, event)) in product(train.items(), repeat=2)
                if event and a > b and (i, j) in relations]
    k = Q(fit_record["factor_squared"])
    need(k >= 1 and (k == 1 or not allowed_cells([span for span, ratio in contrast if ratio >= k], domain)),
         "training pairs exclude every factor below the recorded optimum")
    ranges = allowed_cells([span for span, ratio in contrast if ratio > k], domain)
    expected = [(Q(a), Q(b), left, right) for a, b, left, right in fit_record["optimal_regions"]]
    need(ranges and ranges == expected, "all training-optimal open and closed ranges recovered by sweep")
    a, b, _, _ = sorted(ranges, key=lambda x: (x[0]-x[1], x[0]))[0]
    weight = Q(fit_record["mean_weight"])
    need(weight == (a+b)/2, "prespecified training-only midpoint")
    previous = max((ratio for (lo, hi), ratio in contrast if lo <= 0 <= hi), default=Q(1))
    need(previous == Q(fit_record["training_zero_weight_factor_squared"]), "literal amplitude-only training factor")
    return k, ranges, weight, previous


def check_value(saved, anchors, extreme):
    value = extreme(anchors.values()) if anchors else None
    if value is None:
        need(saved is None, "no directional source in the archived training tests")
    else:
        row, stated = saved
        need(Q(stated) == anchors[row] == value, "literal training anchor attains forecast bound")
    return value


def criterion(at, lower, upper, factor, observed, event):
    lo = max((n for span, n in lower if span[0] <= at <= span[1]), default=None)
    hi = min((n for span, n in upper if span[0] <= at <= span[1]), default=None)
    return (lo is not None and hi is not None,
            (not event or lo is None or lo**2 <= observed**2*factor) and (hi is None or observed**2 <= hi**2*factor))


def verify_robust(row, train, relations, regions, factor, n, event, counts):
    i = row["row"]
    lower = [(relations[j, i], life) for j, (_, life, _) in train.items() if (j, i) in relations]
    upper = [(relations[i, j], life) for j, (_, life, failed) in train.items() if failed and (i, j) in relations]
    knots = {x for span, _ in lower+upper for x in span}
    supported = covers = True
    for a, b, left, right in regions:
        edges = [a, *sorted(k for k in knots if a < k < b), b]
        probes = edges[1:-1] + [(x+y)/2 for x, y in pairwise(edges) if x < y]
        if left:
            probes.append(a)
        if right:
            probes.append(b)
        for at in probes:
            both, admits = criterion(at, lower, upper, factor, n, event)
            supported &= both
            covers &= admits
            counts["weight_support_cells_checked"] += 1
    need(row["two_sided_at_every_optimum"] == supported and row["raw_compatible_at_every_optimum"] == covers,
         "literal support and event/stop scoring throughout the training-optimal domain")


def check_forecasts(held, train, relations, k, weight, reported, counts, regions=None):
    optimum = max((a/b for (i, (_, a, _)), (j, (_, b, event)) in product(held.items(), repeat=2)
                   if event and active(relations, i, j, weight)), default=Q(1))
    optimum = max(optimum, Q(1))
    need([row["row"] for row in reported["heldouts"]] == list(held), "full withheld worksheet roster")
    for row in reported["heldouts"]:
        i = row["row"]
        _, n, event = held[i]
        need(Q(row["cycles"]) == n and row["event"] == event, "same literal event or censoring")
        lows = {j: life for j, (_, life, _) in train.items() if active(relations, j, i, weight)}
        highs = {j: life for j, (_, life, failed) in train.items() if failed and active(relations, i, j, weight)}
        lo = check_value(row["lower_anchor"], lows, max)
        hi = check_value(row["upper_anchor"], highs, min)
        need(lo is None or hi is None or lo <= k*hi, "nonempty exact life interval")
        support = {(True, True): "two_sided", (True, False): "lower_only", (False, True): "upper_only", (False, False): "unbounded"}
        status = "contained" if event else "stop_compatible"
        possible = True
        if hi is not None:
            above = n/hi
            optimum = max(optimum, above**2/k)
            possible &= above <= k
            if above**2 > k:
                status = "above_upper"
        if event and lo is not None:
            below = lo/n
            optimum = max(optimum, below**2/k)
            possible &= below <= k
            if below**2 > k:
                status = "below_lower"
        need(row["raw_status"] == status and row["support"] == support[lo is not None, hi is not None]
             and row["compatible_at_training_factor"] == possible, "exact raw and widened held-out comparisons")
        counts["test_forecasts_checked"] += 1
        if regions is not None:
            verify_robust(row, train, relations, regions, k, n, event, counts)
    need(Q(reported["heldout_joint_factor_squared"]) == optimum and reported["joint_compatible_at_training_factor"] == (optimum <= k),
         "minimum joint held-out widening with the selected coefficient")


def controls():
    domain = Q(0), Q(1)
    spans = [(Q(a, 2), Q(b, 2), Q(cost)) for a in range(3) for b in range(a, 3) for cost in (2, 3)]
    total = 0
    for sample in product(spans, repeat=3):
        z, intervals, weight = fit(sample, domain)
        actual = min(max((cost for a, b, cost in sample if a <= w <= b), default=1) for w in (Q(x, 4) for x in range(5)))
        need(z == actual and intervals == allowed_cells([(a, b) for a, b, cost in sample if cost > z], domain)
             and max((cost for a, b, cost in sample if a <= weight <= b), default=1) == z, "exhaustive toy transitions")
        total += 1
    for a, b in product((0, 1, 2), repeat=2):
        left, right = (0, 2, a, 0), (2, 0, b, 0)
        need(comparison(((Q(a), Q(0)), (Q(0), Q(2))), ((Q(b), Q(2)), (Q(0), Q(0))), domain)
             == literal_relation(left, right, Q(0), domain), "cross-check coordinate ties")
    return total+9


def audit(plan, prior, original, source, historical, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()) and saved["inherited_summary"] == historical["summary"],
         "first capture and exact historical summaries")
    domain = tuple(map(Q, plan["mean_weight_domain"]))
    zero = Q(original["axial_zero_band_MPa"])
    sheets = raw_rows(source)
    counts = Counter()
    need(sheets.keys() == saved["folds"].keys(), "complete material roster")
    for material, rows in sheets.items():
        groups = defaultdict(dict)
        for i, row in rows.items():
            groups[literal_programme(row[0], zero, prior)][i] = row
        need(groups.keys() == saved["folds"][material].keys() == historical["folds"][material].keys(), "literal withheld programme roster")
        relations = {(i, j): span for i, j in product(rows, repeat=2)
                     if (span := literal_relation(rows[i][0], rows[j][0], zero, domain)) is not None}
        counts["literal_source_rows"] += len(rows)
        counts["literal_runouts"] += sum(v[2] == 0 for v in rows.values())
        counts["order_intervals_checked"] += len(relations)
        for family, held in groups.items():
            fold = saved["folds"][material][family]
            need(fold.keys() == set(plan["training_arms"]), "complete fit roles")
            for name, card in fold.items():
                train = {i: row for i, row in rows.items() if i not in held and (name == "runouts_retained" or row[2])}
                k, regions, weight, baseline = checked_ranges(relations, train, card, domain)
                old_name = name if name == "runouts_retained" else "events_with_refitted_factor"
                before = historical["folds"][material][family]["component_amplitudes"]["arms"][old_name]
                need(Q(before["factor_squared"]) == baseline, "same amplitude-only training factor as the parent")
                check_forecasts(held, train, relations, baseline, Q(0), before, counts)
                check_forecasts(held, train, relations, k, weight, card, counts, regions)
                counts["whole_programme_training_roles"] += 1
    need(saved["summary"] == tally(saved["folds"], plan["training_arms"]), "exact verified role summaries")
    return {"status": "PASS", "exhaustive_toy_cases": controls(), **counts}
