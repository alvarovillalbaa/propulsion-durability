"""Fit a continuous mean-stress weight on whole-programme training folds."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-censored-program-transfer-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/opole-censored-program-transfer-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_mean_weight.py", "audit_mean_weight.py")

sys.path.insert(0, str(PARENT))
import run_program_transfer as parent
from run_program_transfer import claim, coordinates, digest, encode, need, programme, read, read_tests, score


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    proof = read(RECEIPT)
    need(pin == digest(RECEIPT) and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["byte_identical_replay"], "pinned programme transfer evidence")
    for path, expected in proof["files_sha256"].items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined pinned input")
    prior, original, source, _, method = parent.bind()
    outcome = PARENT / "results/study.json"
    need(digest(parent.FREEZE) == proof["freeze_sha256"] and read(parent.FREEZE) == method
         and digest(outcome) == proof["study_sha256"]
         and read(PARENT / "results/first-attempt.json") == {"study": prior["study"], "freeze_sha256": proof["freeze_sha256"]},
         "same first programme-transfer capture")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, prior, original, source, read(outcome), freeze


def lines(stress, zero):
    amps = coordinates(stress, "component_amplitudes", zero)
    means = stress[:2]
    need(min(*amps, *means) >= 0, "registered nonnegative stress cohort")
    return tuple(zip(amps, means, strict=True))


def comparison(a, b, domain):
    """Closed part of the domain where load a dominates load b."""
    lo, hi = domain
    for (x, y), (v, w) in zip(a, b, strict=True):
        level, slope = x-v, y-w
        if slope > 0:
            lo = max(lo, -level/slope)
        elif slope < 0:
            hi = min(hi, -level/slope)
        elif level < 0:
            return None
    return (lo, hi) if lo <= hi else None


def free_regions(closed, domain):
    lo, hi = domain
    cursor, include_cursor = lo, True
    out = []
    for a, b in sorted(closed):
        if a > cursor:
            out.append((cursor, a, include_cursor, False))
        if b >= cursor:
            cursor, include_cursor = b, False
    if cursor < hi or include_cursor:
        out.append((cursor, hi, include_cursor, True))
    return out


def fit(risks, domain):
    ratios = sorted({Q(1), *(k for a, b, k in risks)})

    def region(k):
        return free_regions([(a, b) for a, b, v in risks if v > k], domain)

    left, right = 0, len(ratios)-1
    while left < right:
        mid = (left+right)//2
        if region(ratios[mid]):
            right = mid
        else:
            left = mid+1
    factor = ratios[left]
    intervals = region(factor)
    a, b, _, _ = max(intervals, key=lambda x: (x[1]-x[0], -x[0]))
    return factor, intervals, (a+b)/2


def intersects(a, b):
    x, y = max(a[0], b[0]), min(a[1], b[1])
    if x < y:
        return True
    return x == y and all((a0 < x or left) and (x < b0 or right) for a0, b0, left, right in (a, b))


def risks_for(rows, relations):
    return [(*relations[i, j], life/shorter) for (i, _, life, _), (j, _, shorter, event) in product(rows, repeat=2)
            if event and life > shorter and (i, j) in relations]


def available(a, b, relations, weight):
    interval = relations.get((a, b))
    return interval is not None and interval[0] <= weight <= interval[1]


def forecasts(held, train, relations, weight):
    return {i: (max(((n, j) for j, _, n, _ in train if available(j, i, relations, weight)), default=(None, None)),
                min(((n, j) for j, _, n, e in train if e and available(i, j, relations, weight)), default=(None, None)))
            for i, _, _, _ in held}


def uniform_support(held, train, relations, regions, factor, domain):
    outcomes = {}
    for i, _, n, e in held:
        below = [(relations[j, i], life) for j, _, life, _ in train if (j, i) in relations]
        above = [(relations[i, j], life) for j, _, life, event in train if event and (i, j) in relations]
        noncovered = [(*interval, True, True) for interval, life in below if e and life**2 > factor*n**2]
        noncovered += [(*interval, True, True) for interval, life in above if n**2 > factor*life**2]
        absent = [part for direction in (below, above) for part in free_regions([interval for interval, _ in direction], domain)]
        outcomes[i] = {"two_sided_at_every_optimum": not any(intersects(r, s) for r, s in product(regions, absent)),
                       "raw_compatible_at_every_optimum": not any(intersects(r, s) for r, s in product(regions, noncovered))}
    return outcomes


def tally(folds, arms):
    totals = {}
    for material, programs in folds.items():
        current = totals[material] = {arm: Counter() for arm in arms}
        for fold in programs.values():
            for arm, card in fold.items():
                count = current[arm]
                count["programmes"] += 1
                count["joint_compatible_at_training_factor"] += card["joint_compatible_at_training_factor"]
                for row in card["heldouts"]:
                    count["tests"] += 1
                    if row["event"]:
                        two = row["support"] == "two_sided"
                        count["failure_tests"] += 1
                        count["two_sided_failures"] += two
                        count["contained_two_sided_failures"] += two and row["raw_status"] == "contained"
                        count["two_sided_at_every_optimum"] += row["two_sided_at_every_optimum"]
                        count["contained_two_sided_at_every_optimum"] += row["two_sided_at_every_optimum"] and row["raw_compatible_at_every_optimum"]
                        count["raw_failure_misses"] += row["raw_status"] != "contained"
                    else:
                        count["runouts"] += 1
                        count["runouts_with_upper"] += row["upper_anchor"] is not None
                        count["runout_misses"] += row["raw_status"] == "above_upper"
    return totals


def evaluate(plan, prior, original, source, saved_parent, marker):
    domain = tuple(map(Q, plan["mean_weight_domain"]))
    zero = Q(original["axial_zero_band_MPa"])
    results = {}
    for material, rows in read_tests(source, original["sheets"]):
        groups = defaultdict(list)
        vectors = {i: lines(stress, zero) for i, stress, _, _ in rows}
        for row in rows:
            groups[programme(prior, row[1], zero)].append(row)
        historical = saved_parent["folds"][material]
        need(groups.keys() == historical.keys(), "same programme roster")
        relations = {(i, j): comparable for i, j in product(vectors, repeat=2)
                     if (comparable := comparison(vectors[i], vectors[j], domain)) is not None}
        output = results[material] = {}
        for family, held in sorted(groups.items()):
            ids = {i for i, _, _, _ in held}
            train = [row for row in rows if row[0] not in ids]
            fully_observed = [row for row in train if row[-1]]
            inside = risks_for(held, relations)
            modes = output[family] = {}
            for name in plan["training_arms"]:
                active = train if name == "runouts_retained" else fully_observed
                risks = risks_for(active, relations)
                k, regions, weight = fit(risks, domain)
                baseline = max((ratio for a, b, ratio in risks if a <= 0 <= b), default=Q(1))
                baseline_within = max((ratio for a, b, ratio in inside if a <= 0 <= b), default=Q(1))
                old_arm = "runouts_retained" if name == "runouts_retained" else "events_with_refitted_factor"
                need(score(held, forecasts(held, active, relations, Q(0)), baseline, baseline_within)
                     == historical[family]["component_amplitudes"]["arms"][old_arm], "zero weight reproduces complete inherited forecast")
                within = max((ratio for a, b, ratio in inside if a <= weight <= b), default=Q(1))
                outcome = score(held, forecasts(held, active, relations, weight), k, within)
                uniform = uniform_support(held, active, relations, regions, k, domain)
                for row in outcome["heldouts"]:
                    row.update(uniform[row["row"]])
                modes[name] = {"mean_weight": weight, "optimal_regions": regions, "training_zero_weight_factor_squared": baseline,
                               **outcome}
    return marker | {"folds": results, "summary": tally(results, plan["training_arms"]),
                     "inherited_summary": saved_parent["summary"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh mean-weight transfer study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned mean-weight method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(*inputs, marker))
        print(digest(result))
        return
    need(digest(result) == args.study_sha256 and read(first) == marker, "pinned first mean-weight outcome")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(*inputs, marker)), "byte-identical mean-weight transfer replay")
        print(args.study_sha256)
    else:
        from audit_mean_weight import audit
        proof = audit(*inputs, read(result), marker)
        sys.stdout.buffer.write(encode(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
