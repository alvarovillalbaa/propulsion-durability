"""Audit the relaxed growth hulls and the nominal lattice thresholds."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
import sys

from run_retreat import HERE, PARENT, bind, digest, encode, frozen, inputs, need, read

sys.path.insert(0, str(PARENT))
from audit_drift import excluded_intervals, interpolate, verify_witnesses
from sharp_drift import optimize
sys.path.pop(0)


def checked_projection(sites, first, last, width, fit, noise, radius, caps, retreat, stats):
    from area import area_interval

    after = [v+retreat for v in last]
    fitted = optimize(sites, first, after, width, fit, noise, radius, caps, area_interval,
                      integrate=interpolate, domain=excluded_intervals)
    stats["shift_witnesses"] += verify_witnesses(fitted, sites, first, after, width, fit, noise, caps, radius)
    for card in fitted.values():
        pair = card["ordered"]
        low, high = card["uncoupled"] if card["uncoupled"] is not None else (None, None)
        if low is not None:
            card["uncoupled"] = (low - width*retreat, high - width*retreat)
        if pair is not None:
            lo, hi = pair
            need(lo >= 0, "lifted problem is pointwise ordered")
            card["ordered"] = (lo - width*retreat, hi - width*retreat)
    return fitted


def verify_pair(row, expected, sites, fit, plan, design, stats):
    a, b, before, after, truth, inherited = expected
    need((row["earlier"], row["later"], Q(row["truth_mm2"])) == (list(a), list(b), truth), "same projected area and checkpoint labels")
    radius = Q(design["primary_radius_mm"])
    width, noise = Q(design["span_mm"]), Q(design["axial_error_mm"])
    drift = radius*Q(design["drift_cap_per_radius"])
    shifts = sorted({radius*Q(w) for w in design["shifts_per_radius"]})
    whole = dict(zip(plan["translation_arms"], (2*radius, drift, Q(0)), strict=True))
    need(row["by_retreat_mm"].keys() == set(plan["retreat_allowance_mm"]), "registered sensitivity grid")
    previous = {}
    seen_nominal = {}
    weight = [(2*(i%2)-1)*noise for i in range(len(sites))]
    for r in plan["retreat_allowance_mm"]:
        cap = Q(r)
        results = []
        for pattern, u, v in product(("zero", "alternating"), shifts, shifts):
            old = [before.at(x+u) for x in sites]
            new = [after.at(x+v) for x in sites]
            if pattern == "alternating":
                old = [x-y for x,y in zip(old,weight,strict=True)]
                new = [x+y for x,y in zip(new,weight,strict=True)]
            arms = {k: x for k, x in whole.items() if abs(v-u) <= x}
            fitted = checked_projection(sites, old, new, width, fit, noise, radius, arms, cap, stats)
            for arm, card in fitted.items():
                lo, hi = card["ordered"]
                need(lo <= truth <= hi, "observed archived area stays inside the relaxed hull")
                key = pattern, u, v, arm
                if key in previous:
                    old_lo, old_hi = previous[key]
                    need(lo <= old_lo <= old_hi <= hi, "relaxation cannot narrow an interval")
                previous[key] = lo, hi
            results.append({"pattern": pattern, "shift_mm": [u,v], "intervals_mm2": fitted})
            if u == v == 0 and pattern == "zero":
                seen_nominal[cap] = fitted
            stats["injections"] += 1
        saved = row["by_retreat_mm"][r]
        pins = sha256(encode(results)).hexdigest()
        need(pins == saved["scenarios_sha256"] and len(results) == saved["scenarios"], "independent exact fitted scenarios")
        need(cap or pins == inherited["scenarios_sha256"], "unchanged zero-allowance projection")
        need(json.loads(encode(seen_nominal[cap])) == saved["nominal"], "independent nominal intervals")
        for key in whole:
            eligible = [(u == v, r["intervals_mm2"][key]["ordered"])
                        for r in results if key in r["intervals_mm2"] for u,v in [r["shift_mm"]]]
            lowers = [p[0] for _, p in eligible]
            matched = [p[0] for same, p in eligible if same]
            expected = {"admitted": len(lowers), "bounded": len(lowers), "covered": len(lowers), "positive": sum(x>0 for x in lowers),
                        "equal_shift_injections": len(matched), "equal_shift_positive": sum(x>0 for x in matched),
                        "sum_lower_mm2": sum(lowers)}
            need(json.loads(encode(expected)) == saved["arms"][key], "per-arm coverage and positivity")

    def lower(cap, key):
        if cap not in seen_nominal:
            first = [before.at(x) for x in sites]
            last = [after.at(x) for x in sites]
            seen_nominal[cap] = checked_projection(sites, first, last, width, fit, noise, radius, whole, cap, stats)
        return seen_nominal[cap][key]["ordered"][0]

    step = Q(plan["nominal_critical_step_mm"])
    ceiling = plan["nominal_search_max_steps"] * step
    need(row["positive_nominal_frontiers"].keys() == whole.keys(), "three nominal registration arms")
    for key, card in row["positive_nominal_frontiers"].items():
        last = card["last_positive_mm"]
        if last is None:
            value = lower(Q(0), key)
            need(value <= 0 and Q(card["first_nonpositive_mm"]) == 0 and not card["right_censored"] and
                 Q(card["lower_at_nonpositive_mm2"]) == value, "no positive interval even at zero retreat")
        else:
            p = Q(last)
            need(0 <= p <= ceiling and (p/step).denominator == 1 and
                 lower(p, key) == Q(card["lower_at_positive_mm2"]) > 0, "last positive lattice point")
            need(card["right_censored"] == (p == ceiling), "right-censoring only at the registered ceiling")
            if p < ceiling:
                x = p+step
                need(Q(card["first_nonpositive_mm"]) == x and lower(x, key) == Q(card["lower_at_nonpositive_mm2"]) <= 0,
                     "adjacent allowance fails to certify positive growth")
            else:
                need(card["first_nonpositive_mm"] is None and card["lower_at_nonpositive_mm2"] is None, "no witness beyond registered ceiling")
        stats["nominal_frontiers"] += 1


def primary_check(report, plan):
    need(set(report["primary"]) == set(plan["retreat_allowance_mm"]), "summary allowances")
    for r, row in report["primary"].items():
        for arm, saved in row.items():
            sequence = [case["by_retreat_mm"][r]["arms"][arm] for case in report["adjacent"]]
            merged = {key: sum(item[key] for item in sequence) for key in saved if key != "mean_lower_mm2"}
            merged["mean_lower_mm2"] = sum(Q(item["sum_lower_mm2"]) for item in sequence) / merged["bounded"]
            need(json.loads(encode(merged)) == saved, "matched adjacent-case aggregate")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze-sha256", required=True)
    args = p.parse_args()
    plan = read(HERE/"protocol.json")
    pin = args.freeze_sha256
    frozen(plan, pin)
    source = bind(plan)
    design, sites, fit, n, pairs = inputs(source)
    path = HERE/"results/study.json"
    result = read(path)
    need(read(path.with_name("first-attempt.json")) == {"exclusive": True,"freeze_sha256": pin}
         and (result["version"], result["freeze_sha256"], result["source_rows"]) == (plan["version"],pin,n), "verified first frozen attempt")
    stats = dict.fromkeys(("injections", "shift_witnesses", "nominal_frontiers"), 0)
    for row, expected in zip([*result["adjacent"],result["first_to_last"]],pairs,strict=True):
        verify_pair(row, expected, sites, fit, plan, design, stats)
    primary_check(result, plan)
    print(json.dumps({"status":"PASS", "study_sha256":digest(path), **stats}))


if __name__ == "__main__":
    main()
