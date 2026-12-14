"""Compile sharp compatible-subset frontiers for censored fatigue tests."""

import argparse
from fractions import Fraction as Q
from functools import lru_cache
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-multiaxial-order-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/opole-multiaxial-order-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
from ordering import chain_and_antichain, coordinates
from run import claim, digest, encode, need, read, read_tests


def bind():
    plan = read(HERE / "protocol.json")
    proof = read(RECEIPT)
    pin = plan["order_verification_sha256"]
    need(pin == digest(RECEIPT) and proof["exact_replay"] and
         proof["status"] == proof["independent_audit"]["status"] == "PASS", "verified order evidence")
    paths = proof["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, expected in paths.items():
        src = OWNER / path
        need(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined verified dependency")
    source_plan = read(PARENT / "protocol.json")
    workbook = PARENT / "source" / source_plan["source_file"]
    baseline = PARENT / "results/study.json"
    need(digest(baseline) == proof["study_sha256"] and digest(workbook) == source_plan["publisher_sha256"],
         "same audited workbook and baseline")
    method = {"study": plan["study"], "source_sha256": paths, "files_sha256": {
        k: digest(HERE/k) for k in ("README.md", "protocol.json", "run_frontier.py", "audit_frontier.py")}}
    return plan, source_plan, workbook, read(baseline), method


def ordered_conflicts(rows, rule, zero):
    coords = [(number, coordinates(stress, rule, zero), n, event) for number, stress, n, event in rows]
    ratios = []
    for i, current, n, event_i in coords:
        for j, other, m, event_j in coords:
            if event_j and n > m and all(a >= b for a, b in zip(current, other, strict=True)):
                ratios.append((i, j, Q(n, m), not event_i))
    return ratios


def frontier(rows, ratios, treatment, anchors):
    mandatory = treatment != "optional"
    literal = treatment == "mandatory_at_stop"
    addresses = [number for number, *_ in rows]
    stops = {number for number, _, _, event in rows if not event}
    conflicts = [(i, j, critical**2 if literal and stop else critical) for i, j, critical, stop in ratios]
    levels = sorted({Q(1), *(level for _, _, level in conflicts)})

    @lru_cache(maxsize=None)
    def at(index):
        level = levels[index]
        edges = [(i, j) for i, j, needed in conflicts if needed > level]
        forced = {j for i, j in edges if i in stops} if mandatory else set()
        remaining = [i for i in addresses if i not in forced]
        positions = {address: i for i, address in enumerate(remaining)}
        adjacency = [[] for _ in remaining]
        for i, j in edges:
            if i in positions and j in positions:
                adjacency[positions[i]].append(positions[j])
        chains, witness = chain_and_antichain(adjacency, remaining)
        need(len(chains) == len(witness) and (not mandatory or stops <= set(witness)), "sharp compatible subset")
        return (len(witness), sorted(set(addresses)-set(witness)),
                {"forced_omissions": sorted(forced), "nontrivial_chains": [c for c in chains if len(c) > 1]})

    def increasing_indices(lo, hi):
        if at(lo)[0] == at(hi)[0]:
            return []
        if hi-lo == 1:
            return [hi]
        mid = (lo+hi)//2
        return increasing_indices(lo, mid) + increasing_indices(mid, hi)

    jumps = [0, *increasing_indices(0, len(levels)-1)]
    plates = []
    for start, end in pairwise([*jumps, len(levels)]):
        count, omitted, _ = at(start)
        upper_count, _, bound = at(end-1)
        need(count == upper_count, "maximum unchanged on the entire factor plateau")
        plates.append({"start_squared": str(levels[start]), "end_squared_exclusive": str(levels[end]) if end < len(levels) else None,
                       "maximum_admitted": count, "witness_omitted_rows": omitted, "upper_certificate": bound})
    fixed = {str(factor): max(plate["maximum_admitted"] for plate in plates if Q(plate["start_squared"]) <= factor**2)
             for factor in anchors}
    critical = levels[-1]
    forcing = [[i,j] for i,j,level in conflicts if level == critical]
    need(Q(plates[-1]["start_squared"]) == critical and plates[-1]["maximum_admitted"] == len(rows),
         "full record admits the last critical value")
    return {"plateaus": plates, "candidate_thresholds": len(levels)-1, "full_admission_factor_squared": str(critical),
            "full_admission_forcing_pairs": forcing, "admitted_at_fixed_factors": fixed}


def build(plan, source_plan, workbook, baseline, marker):
    zero = Q(source_plan["axial_zero_band_MPa"])
    anchor = {(r["material"], r["rule"]): r for r in baseline["outcomes"]
              if r["cohort"] == "all" and r["near_zero"] == "snap"}
    cards = []
    records = runouts = 0
    for material, rows in read_tests(workbook, source_plan["sheets"]):
        records += len(rows)
        runouts += sum(not row[3] for row in rows)
        for rule in plan["orders"]:
            ratios = ordered_conflicts(rows, rule, zero)
            for label in plan["treatments"]:
                card = frontier(rows, ratios, label, plan["factor_anchors"])
                if label == "optional":
                    before = anchor[material, rule]
                    need(card["full_admission_factor_squared"] == before["factor_squared"] and
                         all(card["admitted_at_fixed_factors"][f] == len(rows)-value["minimum_excluded_rows"]
                             for f, value in before["budgets"].items()), "same predecessor minimax and fixed-factor counts")
                cards.append({"material": material, "order": rule, "treatment": label, "records": len(rows), **card})
    need((records, runouts, len(cards)) == (plan["expected_records"], plan["expected_runouts"], plan["expected_roles"]),
         "complete roles and original event flags")
    return marker | {"roles": cards}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh fatigue frontier")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned fatigue-frontier method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256,
              "parent_study_sha256": digest(PARENT/"results/study.json")}
    first, study = OUT/"first-attempt.json", OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, build(*inputs, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned fatigue-frontier outcome")
    if args.action == "replay":
        need(study.read_bytes() == encode(build(*inputs, marker)), "byte-identical fatigue-frontier replay")
        print(args.study_sha256)
    else:
        from audit_frontier import audit
        sys.stdout.buffer.write(encode(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
