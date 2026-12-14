"""Transfer an Opole mean-stress coordinate weight with recipient-only life anchors."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-mean-weight-transfer-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/12-02/opole-mean-weight-transfer-verification.json"
OUT = HERE / "results"
FREEZE = HERE / "freeze.json"
FILES = ("README.md", "protocol.json", "run_cross_material.py", "audit_cross_material.py")
ARMS = ("recipient", "donor", "amplitude")
DOMAIN = Q(0), Q(1)

sys.path.insert(0, str(PARENT))
import recapture
from recapture import claim, digest, encode, need, read
from run_mean_weight import comparison, fit, forecasts, lines, programme, read_tests, risks_for, score


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    proof = read(RECEIPT)
    need(pin == digest(RECEIPT) and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["byte_identical_replay"], "pinned exact mean-weight result")
    for path, expected in proof["files_sha256"].items():
        source = OWNER / path
        need(source.resolve() == source and source.is_relative_to(OWNER) and digest(source) == expected,
             f"pinned original bytes: {path}")
    (_, prior, original, source, baseline), _ = recapture.bind()
    archived = read(PARENT / "results/study.json")
    need(archived["freeze_sha256"] == proof["freeze_sha256"]
         and digest(PARENT / "results/study.json") == proof["study_sha256"], "same parent outcome")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin,
              "files_sha256": {path: digest(HERE / path) for path in FILES}}
    return (prior, original, source, baseline, archived), freeze


def factor_at(risks, weight):
    return max((ratio for lo, hi, ratio in risks if lo <= weight <= hi), default=Q(1))


def width(row, factor):
    return Q(factor)*Q(row["upper_anchor"][1])/Q(row["lower_anchor"][1])


def summarize(folds):
    result = {}
    for material, groups in folds.items():
        totals = {arm: Counter() for arm in ARMS}
        paired = Counter()
        for fold in groups.values():
            paired["programmes"] += 1
            paired["donor_programme_removed"] += fold["donor_fit"]["excluded_donor_rows"] > 0
            paired["changed_weight"] += fold["donor_fit"]["mean_weight"] != fold["recipient_weight"]
            roles = fold["roles"]
            donor_factor, recipient_factor = (Q(roles[arm]["factor_squared"]) for arm in ("donor", "recipient"))
            need(donor_factor >= recipient_factor, "local minimax factor attained")
            paired["higher_recipient_factor"] += donor_factor > recipient_factor
            for name, card in roles.items():
                for row in card["heldouts"]:
                    count = totals[name]
                    count["tests"] += 1
                    if row["event"]:
                        two = row["support"] == "two_sided"
                        count["failures"] += 1
                        count["two_sided_failures"] += two
                        count["contained_two_sided_failures"] += two and row["raw_status"] == "contained"
                    else:
                        count["runouts"] += 1
                        count["runouts_with_upper"] += row["upper_anchor"] is not None
                        count["runouts_excluded"] += row["raw_status"] == "above_upper"
            for recipient, donor in zip(roles["recipient"]["heldouts"], roles["donor"]["heldouts"], strict=True):
                need(recipient["row"] == donor["row"] and recipient["event"] == donor["event"], "matched held-out rows")
                if not donor["event"]:
                    continue
                a, b = (row["support"] == "two_sided" for row in (recipient, donor))
                paired["support_gained"] += b and not a
                paired["support_lost"] += a and not b
                if a and b:
                    paired["two_sided_under_both"] += 1
                    paired["contained_recipient"] += recipient["raw_status"] == "contained"
                    paired["contained_donor"] += donor["raw_status"] == "contained"
                    w_rec, w_donor = width(recipient, recipient_factor), width(donor, donor_factor)
                    paired["donor_narrower"] += w_donor < w_rec
                    paired["donor_equal_width"] += w_donor == w_rec
                    paired["donor_wider"] += w_donor > w_rec
        result[material] = {"roles": totals, "matched": paired}
    return result


def evaluate(prior, original, source, baseline, archived, marker):
    zero = Q(original["axial_zero_band_MPa"])
    cohorts = {}
    for material, rows in read_tests(source, original["sheets"]):
        vectors = {i: lines(stress, zero) for i, stress, _, _ in rows}
        relations = {(i, j): interval for i, j in product(vectors, repeat=2)
                     if (interval := comparison(vectors[i], vectors[j], DOMAIN)) is not None}
        groups = defaultdict(list)
        for row in rows:
            groups[programme(prior, row[1], zero)].append(row)
        need(groups.keys() == archived["folds"][material].keys(), "inherited loading programmes")
        cohorts[material] = groups, relations

    folds = {}
    for material, (groups, relations) in cohorts.items():
        donor_material, = cohorts.keys()-{material}
        donor_groups, donor_relations = cohorts[donor_material]
        output = folds[material] = {}
        for name, held in sorted(groups.items()):
            train = [row for key, group in groups.items() if key != name for row in group]
            donor_train = [row for key, group in donor_groups.items() if key != name for row in group]
            donor_risks = risks_for(donor_train, donor_relations)
            kd, donor_regions, borrowed = fit(donor_risks, DOMAIN)
            fit_record = {"material": donor_material, "training_rows": len(donor_train),
                          "excluded_donor_rows": len(donor_groups.get(name, ())), "mean_weight": str(borrowed),
                          "factor_squared": str(kd), "training_zero_weight_factor_squared": str(factor_at(donor_risks, Q(0))),
                          "optimal_regions": [[str(a), str(b), left, right] for a, b, left, right in donor_regions]}
            parent = archived["folds"][material][name]["runouts_retained"]
            weight = Q(parent["mean_weight"])
            recipient_risks, held_risks = risks_for(train, relations), risks_for(held, relations)
            roles = {}
            for role, at in zip(ARMS, (weight, borrowed, Q(0)), strict=True):
                roles[role] = score(held, forecasts(held, train, relations, at),
                                    factor_at(recipient_risks, at), factor_at(held_risks, at))
            recipient = roles["recipient"]
            parent_rows = [{k: row[k] for k in recipient["heldouts"][0]} for row in parent["heldouts"]]
            need(recipient == {k: parent_rows if k == "heldouts" else parent[k] for k in recipient}, "exact archived recipient control")
            need(roles["amplitude"] == baseline["folds"][material][name]["component_amplitudes"]["arms"]["runouts_retained"],
                 "exact archived amplitude control")
            output[name] = {"donor_fit": fit_record, "recipient_weight": str(weight), "roles": roles}
    return marker | {"folds": folds, "summary": summarize(folds)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh material-transfer result")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned material-transfer method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(*inputs, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first material-transfer result")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(*inputs, marker)), "byte-identical material-transfer replay")
        print(args.study_sha256)
    else:
        from audit_cross_material import audit
        proof = audit(*inputs, read(result), marker)
        sys.stdout.buffer.write(encode(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
