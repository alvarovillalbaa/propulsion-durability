"""Independently check the crossover witnesses and affine interpolation."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

from run_continuous import ATTEMPT, STUDY, admit, bind, digest, encode, need, read
from audit_drift import check_case


def check(registration, observations, primary, saved):
    scale = registration["cycle_scale"]
    allowance = Q(observations["single_image_contrast_error_mm2_per_mm_bow"])
    cap = allowance * Q(registration["absolute_bow_limit_mm"])
    need(set(saved) == set(observations["specimens"]), "all archived specimens")
    exact = 0
    cases = 0
    parity = 0
    pivots = 0
    for name, arms in observations["specimens"].items():
        need(set(saved[name]) == set(arms), "both transverse shift roles")
        for arm, source in arms.items():
            cases += 1
            old = primary["specimens"][name][arm]
            row = saved[name][arm]
            start, floor, drift = (Q(row[key]) for key in ("zero_drift_rate", "independent_bow_rate", "crossover_drift"))
            need(start == Q(old["at_drift"]["0"]["minimum"]) and floor == Q(old["at_drift"]["independent"]["minimum"])
                 and drift >= 0 and start - allowance * drift == floor, "exact crossover lower bound")
            samples = source["checkpoints"]
            spans = [Q(b["cycle"] - a["cycle"], scale) for a, b in pairwise(samples)]
            intervals = [(Q(a["minimum"][0]), Q(a["maximum"][0])) for a in samples]
            crossover = row["crossover_proof"]
            n, _, _ = check_case(crossover, intervals, spans, allowance, cap, drift=drift)
            pivots += n
            pivot = row["interpolating_pivot"]
            candidates = [i for i in range(len(samples))
                          if Q(old["at_drift"]["0"]["pivots"][i]["minimum"]) == start
                          and Q(crossover["pivots"][i]["minimum"]) == floor]
            need(pivot == next(iter(candidates), None), "one common feasible branch at both endpoints")
            if pivot is not None:
                exact += 1
                for d, match in old["at_drift"].items():
                    if d != "independent":
                        need(Q(match["minimum"]) == max(floor, start - allowance * Q(d)), "parent rate point parity")
                        parity += 1
                for r, match in old["inverse"].items():
                    r = Q(r)
                    solution = match["minimum"]
                    if r < floor:
                        need(solution is None, "independent floor excludes inverse rate")
                    else:
                        need(Q(solution) == max(0, (start - r) / allowance), "parent continuous inverse parity")
                    parity += 1
    return {"status": "PASS", "cases": cases, "exact_whole_domain_envelopes": exact,
            "crossover_pivots_checked": pivots, "parent_rate_and_inverse_parities": parity}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, registration, observations, primary, record = bind()
    marker = admit(plan, record, args.freeze_sha256)
    need(read(ATTEMPT) == marker and digest(STUDY) == args.study_sha256, "pinned continuous attempt and study")
    study = read(STUDY)
    need(study["study"] == plan["study"] and study["freeze_sha256"] == args.freeze_sha256, "continuous study identity")
    output = check(registration, observations, primary, study["specimens"])
    print(encode(output | {"study_sha256": args.study_sha256}).decode(), end="")
