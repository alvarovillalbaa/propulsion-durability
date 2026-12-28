"""Fit sharp life envelopes with each archived loading programme withheld."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-multiaxial-order-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/opole-multiaxial-order-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_program_transfer.py", "audit_program_transfer.py")

sys.path.insert(0, str(PARENT))
import run as parent
from ordering import coordinates, physical_mode, screen
from run import claim, digest, encode, need, read, read_tests


def bind():
    plan = read(HERE / "protocol.json")
    receipt_pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == receipt_pin, "pinned original Opole order receipt")
    proof = read(RECEIPT)
    needed = proof["files_sha256"]
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["exact_replay"],
         "verified original load order study")
    for path, pin in needed.items():
        src = (OWNER / path).resolve()
        need(src.is_relative_to(OWNER) and digest(src) == pin, "verified original inputs")
    earlier, source, method = parent.bind()
    outcome = PARENT / "results/study.json"
    need(digest(parent.FREEZE) == proof["freeze_sha256"] and read(parent.FREEZE) == method
         and digest(outcome) == proof["study_sha256"]
         and read(PARENT / "results/first-attempt.json") == {"study": earlier["study"], "freeze_sha256": proof["freeze_sha256"]},
         "same first load order outcome")
    need(set(plan["orders"]) <= set(earlier["orderings"])
         and plan["expected_families"].keys() == earlier["sheets"].keys(), "same materials and coordinate rules")
    freeze = {"study": plan["study"], "parent_receipt_sha256": receipt_pin,
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, earlier, source, read(outcome), freeze


def programme(plan, stress, zero):
    sm, tm, _, _ = stress
    sa, ta = coordinates(stress, "component_amplitudes", zero)
    mode = physical_mode(stress, zero)
    tolerance = Q(plan["fraction_assignment_tolerance"])

    def nearest(value, roster):
        labels = list(map(Q, roster))
        within = [label for label in labels if abs(value-label) <= tolerance]
        need(len(within) == 1, "unique nominal programme from stress coordinates")
        return within[0]

    rho = nearest((sm+tm)/(sa+ta), plan["nominal_mean_to_amplitude"])
    ratio = (rho-1)/(rho+1)
    if mode == "combined":
        share = nearest(ta/(sa+ta), plan["nominal_combined_shear_fractions"])
        mode = f"combined_{share/(1-share)}"
    return f"{mode},R={ratio}"


def dominates(a, b):
    return all(x >= y for x, y in zip(a, b, strict=True))


def fitted(rows, order, zero):
    result = screen(rows, order, zero, ())
    return {k: result[k] for k in ("records", "runouts", "factor_squared", "forcing_pair")}


def forecast(held, selected, order, zero):
    # Stress coordinates and training records are the only inputs at this boundary.
    points = [(row, coordinates(stress, order, zero), cycles, event) for row, stress, cycles, event in selected]
    cards = {}
    for row, stress in held:
        at = coordinates(stress, order, zero)
        floor = max(((life, addr) for addr, x, life, _ in points if dominates(x, at)), default=(None, None))
        ceiling = min(((life, addr) for addr, x, life, event in points if event and dominates(at, x)), default=(None, None))
        cards[row] = floor, ceiling
    return cards


def score(holdout, forecasts, k, k_within):
    rows = []
    joint = k_within
    for row, _, life, event in holdout:
        (low, low_row), (high, high_row) = forecasts[row]
        support = "two_sided" if low and high else "lower_only" if low else "upper_only" if high else "unbounded"
        below = bool(event and low is not None and life**2*k < low**2)
        above = bool(high is not None and life**2 > high**2*k)
        raw = "below_lower" if below else "above_upper" if above else "contained" if event else "stop_compatible"
        contact = max(Q(1), (low/life)**2/k if event and low is not None else Q(1),
                      (life/high)**2/k if high is not None else Q(1))
        joint = max(joint, contact)
        rows.append({
            "row": row, "event": event, "cycles": str(life),
            "support": support, "raw_status": raw,
            "lower_anchor": [low_row, str(low)] if low is not None else None,
            "upper_anchor": [high_row, str(high)] if high is not None else None,
            "compatible_at_training_factor": contact <= k,
        })
    return {"factor_squared": str(k), "heldout_joint_factor_squared": str(joint),
            "joint_compatible_at_training_factor": joint <= k, "heldouts": rows}


def summaries(folds, arms):
    outputs = {}
    for material, group in folds.items():
        accumulated = {}
        for card in group.values():
            for rule, role in card.items():
                rule_summary = accumulated.setdefault(rule, {"arms": {arm: Counter() for arm in arms}, "runout_influence": Counter()})
                primary = role["arms"]["runouts_retained"]
                matched = role["arms"]["events_at_retained_factor"]
                refit = role["arms"]["events_with_refitted_factor"]
                influence = rule_summary["runout_influence"]
                influence["folds_with_stricter_event_only_refit"] += Q(refit["factor_squared"]) < Q(primary["factor_squared"])
                for a, b in zip(primary["heldouts"], matched["heldouts"], strict=True):
                    need(a["row"] == b["row"] and a["upper_anchor"] == b["upper_anchor"], "matched-factor removal only changes the lower side")
                    la = a["lower_anchor"]
                    lb = b["lower_anchor"]
                    base = Q(lb[1]) if lb else Q(0)
                    influence["lower_bound_raised"] += la is not None and Q(la[1]) > base
                    influence["new_lower_support"] += la is not None and lb is None
                    influence["new_raw_event_lower_exclusions"] += a["raw_status"] == "below_lower" and b["raw_status"] != "below_lower"
                for name, result in role["arms"].items():
                    count = rule_summary["arms"][name]
                    count["programmes"] += 1
                    count["programmes_jointly_compatible"] += result["joint_compatible_at_training_factor"]
                    for row in result["heldouts"]:
                        count["tests"] += 1
                        count[row["support"]] += 1
                        count["compatible_at_training_factor"] += row["compatible_at_training_factor"]
                        if row["event"]:
                            count["events"] += 1
                            count["two_sided_events"] += row["support"] == "two_sided"
                            count["contained_two_sided_events"] += row["support"] == "two_sided" and row["raw_status"] == "contained"
                            count["events_" + row["raw_status"]] += 1
                        else:
                            count["runouts"] += 1
                            count["runouts_with_finite_upper"] += row["upper_anchor"] is not None
                            count["runouts_above_upper"] += row["raw_status"] == "above_upper"
        outputs[material] = accumulated
    return outputs


def evaluate(plan, earlier, source, baseline, marker):
    zero = Q(earlier["axial_zero_band_MPa"])
    studies = {}
    for material, rows in read_tests(source, earlier["sheets"]):
        groups = defaultdict(list)
        for row in rows:
            groups[programme(plan, row[1], zero)].append(row)
        need(len(groups) == plan["expected_families"][material], "all registered programmes present")
        historical = {r["rule"]: r for r in baseline["outcomes"]
                      if r["material"] == material and r["cohort"] == "all" and r["near_zero"] == "snap"}
        for rule in plan["orders"]:
            need(fitted(rows, rule, zero)["factor_squared"] == historical[rule]["factor_squared"], "exact full-cohort parity")
        folds = studies[material] = {}
        for family, held in sorted(groups.items()):
            ids = {x[0] for x in held}
            train = [row for row in rows if row[0] not in ids]
            events = [row for row in train if row[-1]]
            query = [(i, s) for i, s, _, _ in held]
            roles = folds[family] = {}
            for order in plan["orders"]:
                kept, dropped = fitted(train, order, zero), fitted(events, order, zero)
                k, e = Q(kept["factor_squared"]), Q(dropped["factor_squared"])
                within = Q(fitted(held, order, zero)["factor_squared"])
                with_runouts = forecast(query, train, order, zero)
                events_only = forecast(query, events, order, zero)
                roles[order] = {
                    "training_minima": {"with_runouts": kept, "events_only": dropped},
                    "within_holdout_factor_squared": str(within),
                    "arms": {
                        "runouts_retained": score(held, with_runouts, k, within),
                        "events_at_retained_factor": score(held, events_only, k, within),
                        "events_with_refitted_factor": score(held, events_only, e, within),
                    },
                }
    return marker | {"folds": studies, "summary": summaries(studies, plan["training_arms"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh Opole programme transfer experiment")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned programme transfer method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, evaluate(*inputs, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first programme transfer study")
    if args.action == "replay":
        need(result.read_bytes() == encode(evaluate(*inputs, marker)), "byte-identical Opole programme transfer replay")
        print(args.study_sha256)
    else:
        from audit_program_transfer import audit
        proof = audit(*inputs, read(result), marker)
        sys.stdout.buffer.write(encode(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
