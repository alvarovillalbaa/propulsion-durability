"""Verify full coefficient sensitivity using literal worksheet comparisons."""

from collections import defaultdict
from fractions import Fraction as Q
from itertools import accumulate, product

from audit_program_transfer import literal_programme, raw_rows
from audit_separate_weights import allowed_rectangles, dominance_region, literal_point
from run_optimal_sensitivity import METRICS, archived_state, counts, need, outcome, summarize


def training_boxes(train, relations, optimum):
    pairs = []
    for (i, (_, n, _)), (j, (_, life, event)) in product(train.items(), repeat=2):
        if event and n > life and (box := relations.get((i, j))) is not None:
            pairs.append((box, n / life))
    if optimum > 1:
        need(next(allowed_rectangles({box for box, ratio in pairs if ratio >= optimum}), None) is None,
             "no strictly better training weights exist")
    return {box for box, ratio in pairs if ratio > optimum}


def directed_checks(held, train, relations, factor):
    result = []
    for i, (_, n, failure) in held.items():
        items = []
        for j, (_, life, event) in train.items():
            if failure and (box := relations.get((j, i))) is not None:
                items.append((box, True, life**2 > factor*n**2))
            if event and (box := relations.get((i, j))) is not None:
                items.append((box, False, n**2 > factor*life**2))
        result.append(items)
    return result


def masks_for_axis(items, ranks, count, axis):
    # Each tagged anchor turns on at its first stratum and off just past its last.
    toggle = [0] * (count + 1)
    for i, (box, _, _) in enumerate(items):
        left, right = box[axis]
        toggle[ranks[left]] ^= 1 << i
        toggle[ranks[right] + 1] ^= 1 << i
    return list(accumulate(toggle[:-1], lambda before, event: before ^ event))


def direct_status(held, train, zero, factor, weights):
    a = {i: literal_point(stress, zero, weights) for i, (stress, _, _) in train.items()}
    out = []
    for stress, observed, event in held.values():
        x, y = literal_point(stress, zero, weights)
        lower = max((n for j, (_, n, _) in train.items() if a[j][0] >= x and a[j][1] >= y), default=None)
        upper = min((n for j, (_, n, failure) in train.items() if failure and a[j][0] <= x and a[j][1] <= y), default=None)
        bad = ((event and lower is not None and lower**2 > factor * observed**2)
               or (upper is not None and observed**2 > factor * upper**2))
        out.append(outcome(event, lower is not None, upper is not None, bad))
    return out


def audit_fold(held, train, relations, zero, archived, saved):
    card = archived["roles"]["separate"]
    factor = Q(card["factor_squared"])
    need(factor == Q(saved["factor_squared"]), "same minimum training factor")
    adverse = training_boxes(train, relations, factor)
    checks = directed_checks(held, train, relations, factor)
    boxes = adverse | {box for seq in checks for box, _, _ in seq}
    ranks = [{v: i * 2 for i, v in enumerate(sorted({Q(0), Q(1), *(k for box in boxes for k in box[j])}))}
             for j in (0, 1)]
    xrank, yrank = ranks
    nx, ny = [len(mapping) * 2 - 1 for mapping in ranks]
    allowed = [(1 << nx) - 1] * ny
    for (x0, x1), (y0, y1) in adverse:
        clear = ~((1 << (xrank[x1] + 1)) - (1 << xrank[x0]))
        for point in range(yrank[y0], yrank[y1] + 1):
            allowed[point] &= clear
    coded = []
    for (_, _, failure), items in zip(held.values(), checks, strict=True):
        lower = sum(1 << i for i, (_, lo, _) in enumerate(items) if lo)
        upper = sum(1 << i for i, (_, lo, _) in enumerate(items) if not lo)
        bad = sum(1 << i for i, (_, _, miss) in enumerate(items) if miss)
        coded.append((failure, masks_for_axis(items, xrank, nx, 0), masks_for_axis(items, yrank, ny, 1), lower, upper, bad))

    minimum = [len(held) + 1] * len(METRICS)
    maximum = [-1] * len(METRICS)
    per_test = [set() for _ in held]
    checked = 0
    for j, mask in enumerate(allowed):
        while mask:
            bit = mask & -mask
            i = bit.bit_length() - 1
            mask ^= bit
            statuses = []
            for dest, (event, xm, ym, lo, hi, miss) in zip(per_test, coded, strict=True):
                active = xm[i] & ym[j]
                state = outcome(event, active & lo, active & hi, active & miss)
                dest.add(state)
                statuses.append(state)
            for k, v in enumerate(counts(statuses)):
                minimum[k] = min(minimum[k], v)
                maximum[k] = max(maximum[k], v)
            checked += 1
    need(checked == saved["coefficient_cells"] and checked > 0, "same complete coefficient cell census")
    chosen = tuple(map(Q, archived["weights"]))
    expected = direct_status(held, train, zero, factor, chosen)
    need(expected == [archived_state(row) for row in card["heldouts"]], "literal archived forecast states")
    need(saved["tests"] == [{"row": site, "event": row[2], "chosen": st, "possible": sorted(options)}
                            for (site, row), st, options in zip(held.items(), expected, per_test, strict=True)],
         "literal complete outcome sets")
    for k, key in enumerate(METRICS):
        entry = saved["metrics"][key]
        need((entry["min"], entry["chosen"], entry["max"]) == (minimum[k], counts(expected)[k], maximum[k]),
             "same extremes over one shared pair")
        for side in ("min", "max"):
            weights = tuple(map(Q, entry[f"{side}_weight"]))
            need(len(weights) == 2 and all(0 <= w <= 1 for w in weights)
                 and not any(a <= weights[0] <= b and c <= weights[1] <= d for (a, b), (c, d) in adverse),
                 "attaining point belongs to the minimum-factor region")
            need(counts(direct_status(held, train, zero, factor, weights))[k] == entry[side],
                 "literal attaining point reaches its reported extremum")
    return checked


def audit(prior, original, source, archived, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()), "same first optimal-weight capture")
    zero = Q(original["axial_zero_band_MPa"])
    literal = raw_rows(source)
    need(literal.keys() == saved["folds"].keys(), "complete source materials")
    total = cells = folds = runouts = 0
    for material, rows in literal.items():
        groups = defaultdict(dict)
        for i, row in rows.items():
            groups[literal_programme(row[0], zero, prior)][i] = row
        need(groups.keys() == archived["folds"][material].keys() == saved["folds"][material].keys(),
             "same programme holdout")
        relations = {(i, j): box for i, j in product(rows, repeat=2)
                     if (box := dominance_region(rows[i][0], rows[j][0], zero)) is not None}
        for name, held in groups.items():
            train = {i: row for i, row in rows.items() if i not in held}
            cells += audit_fold(held, train, relations, zero, archived["folds"][material][name], saved["folds"][material][name])
            total += len(held)
            runouts += sum(not row[2] for row in held.values())
            folds += 1
    need((total, runouts, folds) == (300, 14, 23) and summarize(saved["folds"]) == saved["summary"], "same full scorecard")
    return {"status": "PASS", "literal_source_rows": total, "runouts": runouts, "programmes": folds,
            "admissible_cells_checked": cells, "attaining_weights_checked": 2 * len(METRICS) * folds}
