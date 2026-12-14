"""Fit two mean-stress coefficients with exact training rectangle exclusions."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import pairwise, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-cross-material-weight-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/opole-cross-material-weight-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
DOMAIN = Q(0), Q(1)

sys.path.insert(0, str(PARENT))
import run_cross_material as parent
from run_cross_material import claim, digest, encode, lines, need, programme, read, read_tests, score, width
from run_mean_weight import comparison, free_regions


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["cross_material_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned cross-material comparison")
    proof = read(RECEIPT)
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"],
         "verified original paired outcome")
    for path, expected in proof["files_sha256"].items():
        src = OWNER / path
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == expected, "confined pinned input")
    (prior, original, source, _, _), method = parent.bind()
    path = PARENT / "results/study.json"
    need(digest(PARENT / "freeze.json") == proof["freeze_sha256"] and read(PARENT / "freeze.json") == method
         and digest(path) == proof["study_sha256"], "same frozen parent result")
    files = ("README.md", "protocol.json", "run_separate_weights.py", "audit_separate_weights.py", "verify_export.py")
    freeze = {"study": plan["study"], "cross_material_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in files}}
    return (prior, original, source, read(path)), freeze


def rectangles(vectors):
    spans = {}
    for i, j in product(vectors, repeat=2):
        x, y = (comparison((a,), (b,), DOMAIN) for a, b in zip(vectors[i], vectors[j], strict=True))
        if x is not None and y is not None:
            spans[i, j] = x, y
    return spans


def risks(rows, spans):
    strongest = {}
    for (i, _, life, _), (j, _, shorter, event) in product(rows, repeat=2):
        rectangle = spans.get((i, j))
        if event and life > shorter and rectangle is not None:
            strongest[rectangle] = max(strongest.get(rectangle, Q(1)), life/shorter)
    return strongest


def free_cells(adverse):
    x_edges = sorted(set(DOMAIN) | {edge for (a, b), _ in adverse for edge in (a, b)})
    strata = [(x, x, True, True) for x in x_edges] + [(a, b, False, False) for a, b in pairwise(x_edges)]
    for a, b, left, right in strata:
        at = (a+b)/2
        blocked = {y for x, y in adverse if x[0] <= at <= x[1]}
        for y in free_regions(blocked, DOMAIN):
            yield (a, b, left, right), y


def factor_at(risk, weights):
    return max((ratio for ((a, b), (c, d)), ratio in risk.items()
                if a <= weights[0] <= b and c <= weights[1] <= d), default=Q(1))


def box_key(box):
    (a, b, _, _), (c, d, _, _) = box
    return (b-a)*(d-c), b-a+d-c, -a, -c


def fit(risk, shared):
    ratios = sorted({Q(1), *risk.values()})

    def cells(at):
        return free_cells([box for box, limit in risk.items() if limit > at])

    lo, hi = 0, len(ratios)-1
    while lo < hi:
        mid = (lo+hi)//2
        if next(cells(ratios[mid]), None) is None:
            lo = mid+1
        else:
            hi = mid
    factor = ratios[lo]
    if factor_at(risk, (shared, shared)) == factor:
        return factor, (shared, shared), None
    box = max(cells(factor), key=box_key)
    weights = tuple((span[0]+span[1])/2 for span in box)
    need(factor_at(risk, weights) == factor, "exact minimax midpoint")
    return factor, weights, box


def anchors(held, train, vectors, weights):
    points = {i: tuple(a+w*m for (a, m), w in zip(v, weights, strict=True)) for i, v in vectors.items()}

    def dominates(i, j):
        return all(a >= b for a, b in zip(points[i], points[j], strict=True))

    return {i: (max(((n, j) for j, _, n, _ in train if dominates(j, i)), default=(None, None)),
                min(((n, j) for j, _, n, event in train if event and dominates(i, j)), default=(None, None)))
            for i, _, _, _ in held}


def summarize(folds):
    summary = {}
    for material, programmes in folds.items():
        totals = {arm: Counter() for arm in ("common", "separate")}
        paired = Counter()
        for fold in programmes.values():
            roles = fold["roles"]
            common, separate = roles["common"], roles["separate"]
            kc, ks = (Q(role["factor_squared"]) for role in (common, separate))
            need(ks <= kc, "the common coefficient is available in the separate fit")
            paired["programmes"] += 1
            paired["lower_training_factor"] += ks < kc
            for arm, card in roles.items():
                total = totals[arm]
                for row in card["heldouts"]:
                    if row["event"]:
                        two = row["support"] == "two_sided"
                        total["failures"] += 1
                        total["two_sided_failures"] += two
                        total["contained_two_sided_failures"] += two and row["raw_status"] == "contained"
                    else:
                        total["runouts"] += 1
                        total["runouts_with_upper"] += row["upper_anchor"] is not None
                        total["runouts_excluded"] += row["raw_status"] == "above_upper"
            for old, new in zip(common["heldouts"], separate["heldouts"], strict=True):
                need((old["row"], old["event"]) == (new["row"], new["event"]), "same withheld rows and censoring")
                if old["event"]:
                    a, b = (row["support"] == "two_sided" for row in (old, new))
                    paired["support_gained"] += b and not a
                    paired["support_lost"] += a and not b
                    if a and b:
                        paired["two_sided_under_both"] += 1
                        paired["contained_common"] += old["raw_status"] == "contained"
                        paired["contained_separate"] += new["raw_status"] == "contained"
                        wc, ws = width(old, kc), width(new, ks)
                        paired["narrower"] += ws < wc
                        paired["equal_width"] += ws == wc
                        paired["wider"] += ws > wc
        summary[material] = {"roles": totals, "matched": paired}
    return summary


def evaluate(prior, original, source, archived, marker):
    zero = Q(original["axial_zero_band_MPa"])
    folds = {}
    for material, rows in read_tests(source, original["sheets"]):
        vectors = {i: lines(stress, zero) for i, stress, _, _ in rows}
        spans = rectangles(vectors)
        grouped = defaultdict(list)
        for row in rows:
            grouped[programme(prior, row[1], zero)].append(row)
        need(grouped.keys() == archived["folds"][material].keys(), "same programme holdouts")
        folds[material] = programmes = {}
        for name, held in sorted(grouped.items()):
            train = [row for key, group in grouped.items() if key != name for row in group]
            conf, held_conf = risks(train, spans), risks(held, spans)
            saved = archived["folds"][material][name]
            shared = Q(saved["recipient_weight"])
            factor, weights, box = fit(conf, shared)
            new = score(held, anchors(held, train, vectors, weights), factor, factor_at(held_conf, weights))
            common = score(held, anchors(held, train, vectors, (shared, shared)),
                           factor_at(conf, (shared, shared)), factor_at(held_conf, (shared, shared)))
            need(common == saved["roles"]["recipient"], "exact archived common-coefficient control")
            programmes[name] = {"weights": list(map(str, weights)), "common_weight": str(shared),
                                "optimal_box": [[str(a), str(b), l, r] for a, b, l, r in box] if box else None,
                                "roles": {"common": common, "separate": new}}
    return marker | {"folds": folds, "summary": summarize(folds)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh separate-weight study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned separate-weight method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(*inputs, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned separate-weight result")
    if args.action == "replay":
        need(study.read_bytes() == encode(evaluate(*inputs, marker)), "byte-identical separate-weight replay")
        print(digest(study))
    else:
        from audit_separate_weights import audit
        sys.stdout.buffer.write(encode(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
