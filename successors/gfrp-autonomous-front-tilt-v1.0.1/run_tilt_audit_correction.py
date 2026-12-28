"""Correct the fraction key audit and verify the preserved tilt study."""

import argparse
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-autonomous-front-tilt-v1")
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_autonomous_tilt as primary
from run_autonomous_tilt import PHASES, claim, digest, encoded, load, phase_lists, prior, require
from audit_autonomous_tilt import (clock_orders, controls, feasible_regions, independent_geometry,
                                   inequalities, order_at, possible_region, reread)


def bind():
    plan = load(HERE / "protocol.json")
    *inputs, method = primary.bind()
    source = {OWNER / p: h for p,h in method["source_sha256"].items()}
    source.update({PARENT / p: h for p,h in method["files_sha256"].items()})
    failure = PARENT / "results/audit-failure.json"
    first = PARENT / "results/first-attempt.json"
    source.update({failure: digest(failure), first: digest(first), primary.FREEZE: plan["prior_freeze_sha256"],
                   primary.STUDY: plan["prior_study_sha256"]})
    require(load(failure)["status"] == "FAIL" and load(primary.FREEZE) == method, "retained capture and audit failure")
    for path, want in source.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == want, "confined pinned sources")
    files = ("README.md", "protocol.json", "run_tilt_audit_correction.py")
    freeze = {"study": plan["study"], "source_sha256": {str(p.relative_to(OWNER)): sha for p,sha in source.items()},
              "files_sha256": {p: digest(HERE/p) for p in files}}
    return plan, inputs, load(primary.STUDY), freeze


def pair_certificate(plan, frames, tables, recorded):
    edge = Q(recorded["cases"]["equal/shared/unbounded"]["radius_infimum_mm"])
    h = Q(recorded["cases"]["equal/shared/unbounded"]["edge_tilt_mm"])
    pairs = [tuple(next(i for i,f in enumerate(frames) if f[:2] == (s, n)) for s,n in enumerate(cycles))
             for cycles in plan["pair_cycle_ids"]]
    alternatives = []
    for k, pair in enumerate(pairs):
        table = tables[k]
        alternatives.append([possible_region(dict(table[order].lines), edge) for order in (pair, pair[::-1])])
    require(not any(feasible_regions(choice, None) for choice in product(*alternatives)),
            "all independent pair orders exclude the open joint optimum")
    bounds = []
    for table, pair in zip(tables, pairs, strict=True):
        left, right = table[pair].at(h), table[pair[::-1]].at(h)
        require(min(left,right) == 2*edge, "both observed ordering conflicts attain the same limiting tilt")
        bounds.append({"minimum_order_gap_mm_at_optimal_tilt": min(left,right),
                       "zero_translation_tilt_intervals_mm": [possible_region(dict(table[o].lines), Q(0)) for o in (pair, pair[::-1])]})
    return {"cycle_pairs": plan["pair_cycle_ids"], "orientations_excluded": 4, "lower_bound_mm": edge, "strict": True,
            "edge_tilt_mm": h, "pair_bounds": bounds}


def audit(plan, inputs, recorded):
    model, old, source, prev = inputs
    fixtures = controls()
    frames, profiles = prior.read_frames(old, source, reread)
    phases = phase_lists(old["phase_sizes"])
    tables, pairs, ordinates = independent_geometry(model, frames, profiles, phases)
    require(recorded["frames"] == [list(v) for v in frames]
            and recorded["source_rows_reopened"] == sum(len(c.positions) for c in profiles)
            and recorded["cross_specimen_nonaffine_pairs"] == pairs, "same source census and tie exclusions")
    schedules = {}
    for clock_name, interval in old["clock_multiplier_intervals"].items():
        for key in (*PHASES, "shared"):
            ids = (0,1) if key == "shared" else (PHASES.index(key),)
            raw = clock_orders(frames, tuple(phases[i] for i in ids), tuple(map(Q,interval)))
            schedules[clock_name,key] = (ids, {tuple(tuple(g[0] for g in order) for order in orders)
                                              for orders in raw if all(len(g) == 1 for order in orders for g in order)})

    @lru_cache(maxsize=None)
    def chains(idx, order):
        return inequalities(order, tables[idx])

    @lru_cache(maxsize=None)
    def range_for(idx, order, radius):
        return possible_region(chains(idx,order), radius)

    checks = witnesses = 0
    for key, row in recorded["cases"].items():
        clock, scope, limit = key.split("/", 2)
        ids, orders = schedules[clock,scope]
        require(len(orders) == row["eligible_clock_orders"], "complete distinct strict interleavings")
        h,r,e,k,d = (Q(row[x]) for x in ("edge_tilt_mm", "witness_radius_mm", "radius_infimum_mm", "clock_rate", "clock_offset_cycles"))
        cap = None if limit == "unbounded" else Q(limit)
        klo,khi = map(Q,old["clock_multiplier_intervals"][clock])
        require((cap is None or abs(h) <= cap) and klo <= k <= khi and e >= 0
                and r == e+Q(model["fixture_increment_mm"])*(not row["attained_at_infimum"]), "admissible tilt and clock")
        if e > 0 or not row["attained_at_infimum"]:
            for candidate in orders:
                regions = [range_for(idx, order, e) for idx,order in zip(ids, candidate, strict=True)]
                require(not feasible_regions(regions, cap), "no smaller allowance in the full clock and tilt set")
                checks += 1
        strict = []
        for idx in ids:
            w = row["witnesses"][PHASES[idx]]
            groups = order_at(frames, phases[idx], k, d)
            order = tuple(g[0] for g in groups)
            require(all(len(g) == 1 for g in groups) and list(order) == w["order"], "attaining clock realizes registered order")
            offsets = {int(i): Q(v) for i,v in w["offsets_mm"].items()}
            require(offsets.keys() == set(order) and all(abs(v) <= r for v in offsets.values()), "translation envelope")
            require(all(tables[idx][i,j].at(h)+offsets[i]-offsets[j] < 0 for i,j in pairs_of(order)),
                    "strict actual witness across the strip")
            strict.append(max(m*h+b for m,b in chains(idx,order).items()))
            witnesses += 1
        peak = max(strict)
        require(e == max(Q(0), peak/2) and row["attained_at_infimum"] == (peak < 0), "exact boundary from attaining order")
        if cap == 0:
            earlier = prev["cases"][f"strip/translation/{clock}/{scope}"]
            require(e == Q(earlier["radius_infimum_mm"]) and row["attained_at_infimum"] == earlier["attained_at_infimum"],
                    "same zero-tilt result as the predecessor")
    return {"status": "PASS", "controls": fixtures, "cases": len(recorded["cases"]), "literal_witnesses": witnesses,
            "strict_region_exclusions": checks, "independent_common_mesh_ordinates": ordinates,
            "cross_specimen_nonaffine_pairs": pairs, "clock_independent_pair_certificate": pair_certificate(plan, frames, tables, recorded)}


def pairs_of(order):
    return ((i,j) for n,i in enumerate(order) for j in order[n+1:])


def verify_science(inputs, recorded):
    marker = {k: recorded[k] for k in ("study", "freeze_sha256")}
    require(encoded(primary.evaluate(*inputs, marker)) == primary.STUDY.read_bytes(), "same preserved scientific bytes")


def result(plan, inputs, recorded, marker):
    return marker | {"prior_capture_sha256": plan["prior_study_sha256"], "independent_audit": audit(plan, inputs, recorded)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, inputs, recorded, frozen = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh audit correction")
        claim(FREEZE, frozen)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == frozen and digest(FREEZE) == args.freeze_sha256, "pinned tilt correction freeze")
    marker = {"study": frozen["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        verify_science(inputs, recorded)
        claim(STUDY, result(plan, inputs, recorded, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned tilt correction study")
    audited = result(plan, inputs, recorded, marker)
    require(encoded(audited) == STUDY.read_bytes(), "byte-identical corrected audit")
    if args.action == "replay":
        verify_science(inputs, recorded)
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encoded(audited["independent_audit"] | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
