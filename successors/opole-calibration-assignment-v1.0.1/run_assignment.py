"""Fit every disjoint assignment of Opole training and calibration programmes."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-programme-calibration-v1")
DIRECTIONAL = HERE.with_name("opole-directional-calibration-v1.0.1")
RECEIPTS = OWNER / "docs/results/2026/12-03"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_programme_calibration as parent
from run_programme_calibration import digest, lines, need, observations, programme, read, read_tests, rectangles
from run_separate_weights import box_key, factor_at, free_cells


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, value):
    data = encode(value)
    with path.open("xb") as file:
        file.write(data)


def bind():
    plan = read(HERE / "protocol.json")
    sources = {}
    for label, study in (("programme", PARENT), ("directional", DIRECTIONAL)):
        receipt = RECEIPTS / f"opole-{label}-calibration-verification.json"
        pin = plan[f"{label}_receipt_sha256"]
        evidence = read(receipt)
        need(pin == digest(receipt) and evidence["byte_identical_replay"]
             and evidence["status"] == evidence["independent_audit"]["status"] == "PASS", "verified calibration parent")
        for path, expected in evidence["files_sha256"].items():
            need(sources.setdefault(path, expected) == expected, "shared ancestors match")
        sources[str(receipt.relative_to(OWNER))] = pin
        outcome = study / "results/study.json"
        need(sources.get(str(outcome.relative_to(OWNER))) == evidence["study_sha256"], "pinned parent outcome")
    deviation = read(HERE / "deviation.json")
    failed = HERE.with_name("opole-calibration-assignment-v1")
    failed_freeze = failed / "freeze.json"
    need(digest(failed_freeze) == deviation["failed_freeze_sha256"], "same frozen failed assignment method")
    for path, pin in read(failed_freeze)["files_sha256"].items():
        sources[str((failed / path).relative_to(OWNER))] = pin
    for name, pin in (("freeze.json", deviation["failed_freeze_sha256"]),
                      ("results/first-attempt.json", deviation["failed_first_attempt_sha256"]),
                      ("results/capture-failure.json", deviation["failed_receipt_sha256"])):
        sources[str((failed / name).relative_to(OWNER))] = pin
    for path, expected in sources.items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined verified input")
    recipe, params, original, source, _, frozen = parent.bind()
    need(read(parent.FREEZE) == frozen, "same parent training rule")
    files = ("README.md", "protocol.json", "deviation.json", "run_assignment.py", "audit_assignment.py")
    marker = {"study": plan["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in files}}
    return plan, params, original, source, Q(recipe["reference_weight"]), read(PARENT / "results/study.json"), read(DIRECTIONAL / "results/study.json"), marker


def grouped_risks(groups, spans):
    pair_risk = {}
    for (a, first), (b, second) in product(groups.items(), repeat=2):
        support = {}
        for (i, _, life, _), (j, _, observed, failure) in product(first, second):
            rectangle = spans.get((i, j))
            if failure and life > observed and rectangle is not None:
                ratio = life / observed
                if ratio > support.get(rectangle, 1):
                    support[rectangle] = ratio
        pair_risk[a, b] = support
    return pair_risk


def compiled_rectangles(spans):
    boxes = set(spans.values())
    axes = [sorted({Q(0), Q(1), *(edge for box in boxes for edge in box[axis])}) for axis in (0, 1)]
    x_index, y_index = ({val: 2*i for i, val in enumerate(edges)} for edges in axes)
    x_count = 2*len(axes[0])-1
    leaves = 1 << (x_count-1).bit_length()
    window = {}
    for key in boxes:
        (a, b), (c, d) = key
        start, stop = y_index[c], y_index[d]
        bits = ((1 << (stop - start + 1)) - 1) << start
        # Cover the closed x span with disjoint nodes of the binary range tree.
        left, right = leaves+x_index[a], leaves+x_index[b]+1
        nodes = []
        while left < right:
            if left % 2:
                nodes.append(left)
                left += 1
            if right % 2:
                right -= 1
                nodes.append(right)
            left //= 2
            right //= 2
        window[key] = (nodes, bits)
    return window, x_count, leaves, (1 << (2*len(axes[1])-1))-1


def exact_fit(risk, compiled, reference):
    boxes, x_count, leaves, full = compiled
    active = [(ratio, boxes[key]) for key, ratio in risk.items()]
    ratios = sorted({Q(1), *risk.values()})

    def feasible(factor):
        blocked = [0]*(2*leaves)
        for ratio, (nodes, mask) in active:
            if ratio > factor:
                for i in nodes:
                    blocked[i] |= mask
        for i in range(1, leaves):
            mask = blocked[i]
            blocked[2*i] |= mask
            blocked[2*i+1] |= mask
        return any(bits != full for bits in blocked[leaves:leaves+x_count])

    low, high = 0, len(ratios)-1
    while low < high:
        mid = (low+high)//2
        if feasible(ratios[mid]):
            high = mid
        else:
            low = mid+1
    k = ratios[low]
    if factor_at(risk, (reference, reference)) == k:
        return k, (reference, reference), None
    selected = max(free_cells([key for key, v in risk.items() if v > k]), key=box_key)
    weights = tuple((a+b)/2 for a, b, _, _ in selected)
    need(factor_at(risk, weights) == k, "exact selected coefficient pair")
    return k, weights, selected


def calibration_scores(rows, k):
    lower = []
    upper = []
    for row in rows:
        (left, _), (right, _) = row["anchors"]
        n = row["cycles"]
        if row["event"]:
            if left is not None:
                lower.append(max(Q(1), (left/n)**2/k))
            if right is not None:
                upper.append(max(Q(1), (n/right)**2/k))
    return [max(values, default=None) for values in (lower, upper)]


def applied_factors(first, second):
    return [max(a, b) if a is not None and b is not None else None for a, b in zip(first, second, strict=True)]


def row_cards(rows, k, factors):
    dl, du = factors
    cards = []
    for row in rows:
        left, right = (side[0] for side in row["anchors"])
        lo = left**2/(k*dl) if left is not None and dl is not None else None
        hi = right**2*k*du if right is not None and du is not None else None
        need(lo is None or hi is None or lo <= hi, "ordered fatigue endpoints")
        cards.append([row["row"], row["event"], row["cycles"], lo, hi])
    return cards


def record(tally, card):
    _, event, n, lo, hi = card
    tally["assignments"] += 1
    lower, upper = lo is not None, hi is not None
    tally["lower_available"] += lower
    tally["upper_available"] += upper
    tally["two_sided"] += lower and upper
    x = n*n
    if event:
        below, above = lower and x < lo, upper and x > hi
        tally["below_lower"] += below
        tally["above_upper"] += above
        tally["contained"] += lower and upper and lo <= x <= hi
        tally["two_sided_excluded"] += lower and upper and (below or above)
    else:
        tally["observed_reaches_lower"] += lower and x >= lo
        tally["observed_exceeds_upper"] += upper and x > hi


def card_digest(cards):
    return sha256(encode(cards)).hexdigest()


def material_summary(rows):
    result = {}
    for event, key in ((True, "failures"), (False, "runouts")):
        stats = Counter()
        for item in rows.values():
            if item["event"] != event:
                continue
            c = item["counts"]
            n = c["assignments"]
            stats["specimens"] += 1
            for kind in ("lower_available", "upper_available", "two_sided"):
                stats[f"{kind}_all"] += c[kind] == n
                stats[f"{kind}_some"] += 0 < c[kind] < n
                stats[f"{kind}_never"] += not c[kind]
            tests = ("below_lower", "above_upper", "contained") if event else ("observed_reaches_lower", "observed_exceeds_upper")
            for kind in tests:
                stats[f"{kind}_ever"] += c[kind] > 0
                stats[f"{kind}_all"] += c[kind] == n
            if event:
                stats["contained_and_excluded"] += c["contained"] > 0 and c["below_lower"] + c["above_upper"] > 0
                stats["two_sided_verdict_changes"] += c["contained"] > 0 and c["two_sided_excluded"] > 0
        result[key] = dict(stats)
    return result


def compare_origin(k, weights, train, cards, factors, old, baseline):
    need(k == Q(old["factor_squared"]) and weights == tuple(map(Q, old["weights"]))
         and sorted(row[0] for row in train) == old["training_rows"], "original cyclic fit reproduced")
    convert = lambda x: Q(x) if x is not None else None
    need(factors == [convert(value) for value in baseline["factors_squared"]], "original directional factors reproduced")
    expected = {item["row"]: [convert(x) for x in item["life_bounds_squared"]] for item in baseline["evaluation"]}
    need({row: [lo, hi] for row, _, _, lo, hi in cards} == expected, "original cyclic endpoints reproduced")


def build(plan, params, original, source, reference, archived, directional, marker):
    zero = Q(original["axial_zero_band_MPa"])
    fits = {}
    for material, rows in read_tests(source, original["sheets"]):
        groups = defaultdict(list)
        for row in rows:
            groups[programme(params, row[1], zero)].append(row)
        names = sorted(groups)
        need(len(names) == plan["expected_programmes"][material], "same full programme roster")
        vectors = {i: lines(stress, zero) for i, stress, _, _ in rows}
        spans = rectangles(vectors)
        grouped = grouped_risks(groups, spans)
        compiled = compiled_rectangles(spans)
        entries = []
        accumulated = {i: {"programme": key, "event": bool(event), "observed_cycles": n, "counts": Counter(),
                           "lower_squared_range": [], "upper_squared_range": []}
                       for key in names for i, _, n, event in groups[key]}
        cyclic_count = 0
        for excluded in combinations(names, plan["training_exclusions_per_fit"]):
            retained = sorted(set(names) - set(excluded))
            training = [row for key in retained for row in groups[key]]
            adverse = {}
            for pair in product(retained, repeat=2):
                for key, score in grouped[pair].items():
                    if score > adverse.get(key, 1):
                        adverse[key] = score
            k, weights, box = exact_fit(adverse, compiled, reference)
            held = {key: observations(groups[key], training, vectors, weights) for key in excluded}
            calibrations = {key: calibration_scores(held[key], k) for key in excluded}
            roles = {}
            for target in excluded:
                other = [key for key in excluded if key != target]
                factors = applied_factors(*(calibrations[key] for key in other))
                cards = row_cards(held[target], k, factors)
                roles[target] = {"factors_squared": factors, "row_cards_sha256": card_digest(cards)}
                for card in cards:
                    summary = accumulated[card[0]]
                    record(summary["counts"], card)
                    for key, edge in zip(("lower_squared_range", "upper_squared_range"), card[3:], strict=True):
                        if edge is not None:
                            current = summary[key]
                            summary[key] = [min(current[0], edge), max(current[1], edge)] if current else [edge, edge]
                old = archived["folds"][material][target]
                if set(other) == set(old["calibration_programmes"]):
                    compare_origin(k, weights, training, cards, factors, old, directional["folds"][material][target]["endpoint_inclusive"])
                    cyclic_count += 1
            entries.append({"omitted": excluded, "factor_squared": k, "weights": weights, "selected_box": box,
                            "calibration_scores_squared": calibrations, "roles": roles})
        need(cyclic_count == len(names), "every original cyclic assignment reproduced")
        fits[material] = {"programme_count": len(names), "fit_count": len(entries),
                          "roles": 3*len(entries), "cyclic_checks": cyclic_count, "fits": entries,
                          "by_specimen": accumulated, "summary": material_summary(accumulated)}
        print(f"Checked {material}: {len(entries)} refitted triples", file=sys.stderr, flush=True)
    need(sum(group["fit_count"] for group in fits.values()) == plan["expected_training_fits"]
         and sum(group["roles"] for group in fits.values()) == plan["expected_role_assignments"], "complete assignment census")
    return marker | {"materials": fits}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh calibration-assignment study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned calibration-assignment method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, build(*inputs, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned calibration-assignment result")
    if args.action == "replay":
        need(study.read_bytes() == encode(build(*inputs, marker)), "byte-identical calibration-assignment replay")
        print(args.study_sha256)
    else:
        from audit_assignment import audit
        report = audit(*inputs, read(study), marker)
        sys.stdout.buffer.write(encode(report | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
