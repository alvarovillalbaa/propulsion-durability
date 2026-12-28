"""Prove every exact factor plateau from independently parsed source rows."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise, product

from audit import dominates, raw_rows
from run_frontier import need


def point(card, squared):
    return max(plate["maximum_admitted"] for plate in card["plateaus"] if Q(plate["start_squared"]) <= squared)


def certificates(card, original, stop, thresholds, required, sizes):
    plates = card["plateaus"]
    possible = {Q(1), *thresholds.values()}
    starts = [Q(rec["start_squared"]) for rec in plates]
    need(starts[0] == 1 and set(starts) <= possible and card["candidate_thresholds"] == len(possible)-1,
         "continuous factor domain begins at one with exact source breakpoints")
    need(all(a < b for a,b in pairwise(starts)), "increasing critical factors")
    admissions = [plate["maximum_admitted"] for plate in plates]
    need(all(a < b for a,b in pairwise(admissions)), "each breakpoint increases the admission count")
    for plate, lo, hi in zip(plates, starts, [*starts[1:], None], strict=True):
        need(plate["end_squared_exclusive"] == (str(hi) if hi else None), "adjacent factor intervals without gaps")
        count = plate["maximum_admitted"]
        omit = plate["witness_omitted_rows"]
        need(len(set(omit)) == len(omit) and set(omit) <= original, "literal witness addresses")
        keep = original - set(omit)
        need(len(keep) == count and (not required or stop <= keep), "same subset cardinality and mandatory stops")
        need(all(p <= lo or a not in keep or b not in keep for (a,b),p in thresholds.items()),
             "every admitted row fits on the lower endpoint")

        # A pair at the next breakpoint still conflicts immediately to its left.
        active = {pair for pair,value in thresholds.items() if hi is not None and value >= hi}
        forced = {b for a,b in active if a in stop} if required else set()
        upper = plate["upper_certificate"]
        need(sorted(forced) == upper["forced_omissions"], "precise omissions forced by mandatory censoring")
        chains = upper["nontrivial_chains"]
        chained = [row for chain in chains for row in chain]
        need(len(chained) == len(set(chained)) and set(chained) <= original-forced, "disjoint conflict chains")
        need(all(len(chain) > 1 and all(edge in active for edge in pairwise(chain)) for chain in chains), "valid chain edges")
        upper_count = len(original) - len(forced) - sum(len(chain)-1 for chain in chains)
        need(upper_count == count, "sharp upper bound at the top of the plateau")
        sizes["certified_plateaus"] += 1
        sizes["checked_conflict_chain_edges"] += sum(len(chain)-1 for chain in chains)

    top = max(possible)
    need(Q(card["full_admission_factor_squared"]) == top == starts[-1] and admissions[-1] == len(original),
         "attained minimum all-record factor")
    used = card["full_admission_forcing_pairs"]
    need(sorted(map(tuple,used)) == sorted(e for e,v in thresholds.items() if v == top), "exact forcing pairs")


def audit(plan, source_plan, workbook, baseline, saved, marker):
    need(all(saved[k] == value for k,value in marker.items()), "same frozen result marker")
    sheets = raw_rows(workbook)
    need(sum(map(len,sheets.values())) == plan["expected_records"] and
         sum(not event for sheet in sheets.values() for _,_,event in sheet.values()) == plan["expected_runouts"],
         "same workbook roster and censoring")
    roles = {(c["material"],c["order"],c["treatment"]): c for c in saved["roles"]}
    need(set(roles) == set(product(sheets,plan["orders"],plan["treatments"])) and
         len(saved["roles"]) == len(roles) == plan["expected_roles"], "complete distinct study roles")
    zero = Q(source_plan["axial_zero_band_MPa"])
    parent = {(r["material"],r["rule"]):r for r in baseline["outcomes"]
              if r["cohort"] == "all" and r["near_zero"] == "snap"}
    sizes = Counter()
    for material,sheet in sheets.items():
        stop = {i for i,(_,_,is_event) in sheet.items() if not is_event}
        for rule in plan["orders"]:
            ratios = {}
            for i,j in product(sheet,repeat=2):
                high, nh, _ = sheet[i]
                low, nl, ended = sheet[j]
                if ended and dominates(high,low,rule,zero) and nh > nl:
                    ratios[i,j] = nh/nl
                sizes["checked_ordered_pairs"] += 1
            related = []
            for label in plan["treatments"]:
                card = roles[material,rule,label]
                need(card["records"] == len(sheet), "same role denominator")
                required = label != "optional"
                thresholds = {pair:ratio**2 if label == "mandatory_at_stop" and pair[0] in stop else ratio
                              for pair,ratio in ratios.items()}
                certificates(card,set(sheet),stop,thresholds,required,sizes)
                need(card["admitted_at_fixed_factors"] == {str(f):point(card,f*f) for f in plan["factor_anchors"]},
                     "same table factors at equality")
                if not required:
                    earlier = parent[material,rule]
                    need(card["full_admission_factor_squared"] == earlier["factor_squared"] and
                         all(len(sheet)-point(card,Q(f)**2) == cfg["minimum_excluded_rows"]
                             for f,cfg in earlier["budgets"].items()), "predecessor agreement")
                related.append(card)
            breaks = {Q(p["start_squared"]) for c in related for p in c["plateaus"]}
            for s in breaks:
                optional, mandatory, literal = (point(c,s) for c in related)
                need(optional >= mandatory >= literal, "nested censoring restrictions over the entire factor domain")
                sizes["nested_breakpoints"] += 1
    return {"status":"PASS", "roles":len(roles), "workbook_rows":sum(map(len,sheets.values())), **sizes}
