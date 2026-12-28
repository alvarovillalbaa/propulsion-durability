"""Independently verify workbook values, order witnesses and chain bounds."""

from fractions import Fraction as Q
from itertools import pairwise
from xml.dom import minidom
from zipfile import ZipFile


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def raw_rows(source):
    sheets = {}
    with ZipFile(source) as book:
        names = [e.getAttribute("name") for e in minidom.parseString(
            book.read("xl/workbook.xml")).getElementsByTagName("sheet")]
        for i, material in enumerate(names, 1):
            doc = minidom.parseString(book.read(f"xl/worksheets/sheet{i}.xml"))
            admitted = {}
            for row in doc.getElementsByTagName("row"):
                idx = int(row.getAttribute("r"))
                if idx == 1:
                    continue
                numbers = {}
                for cell in row.getElementsByTagName("c"):
                    address = cell.getAttribute("r")
                    if address not in {f"{c}{idx}" for c in "ABCDEF"}:
                        continue
                    value, = cell.getElementsByTagName("v")
                    numbers[address[0]] = Q(value.firstChild.nodeValue)
                sm, tm, sa, ta, cycles, event = [numbers[k] for k in "ABCDEF"]
                need(event.denominator == 1 and cycles > 0 and event in (0, 1),
                     "independent worksheet cell parsing")
                admitted[idx] = ((sm, tm, sa, ta), cycles, event)
            sheets[material] = admitted
    return sheets


def in_cohort(stress, cohort, zero):
    sm, tm, sa, ta = stress
    meaningful = abs(sa) > zero
    return {
        "all": True, "bending": meaningful and ta == 0, "torsion": not meaningful and ta > 0,
        "combined": meaningful and ta > 0, "fully_reversed": sm == tm == 0,
    }[cohort]


def dominates(a, b, order, zero):
    aa = abs(a[2]) if abs(a[2]) > zero else 0
    ab = abs(b[2]) if abs(b[2]) > zero else 0
    if order == "von_mises_amplitudes":
        return aa**2 - ab**2 >= 3 * (b[3]**2 - a[3]**2)
    if aa < ab or a[3] < b[3]:
        return False
    return ((order not in {"axial_mean", "both_means"} or a[0] >= b[0])
            and (order not in {"shear_mean", "both_means"} or a[1] >= b[1]))


def check_role(source, role, zero, factors):
    mode, rule = role["cohort"], role["rule"]
    cohort = {i: row for i, row in source.items() if in_cohort(row[0], mode, zero)}
    need(role["records"] == len(cohort) and role["runouts"] == sum(row[2] == 0 for row in cohort.values()),
         "same role count and event flags")
    delta = zero if role["near_zero"] == "snap" else Q(0)
    relations = {
        (i, j) for i in cohort for j in cohort
        if dominates(cohort[i][0], cohort[j][0], rule, delta)
    }
    witness = {i: Q(y) for i, y in role["whole_cohort_scaled_life_witness"]}
    need(set(witness) == set(cohort) and len(witness) == len(role["whole_cohort_scaled_life_witness"]),
         "complete life witness")
    ratio = Q(role["factor_squared"])
    need(ratio >= 1, "discrepancy factor is at least one")
    for i, (_, cycles, event) in cohort.items():
        need(witness[i] >= cycles and (not event or witness[i] <= ratio * cycles), "source cycle interval")
    need(all(witness[i] <= witness[j] for i, j in relations), "witness respects whole-cohort partial order")
    pair = role["forcing_pair"]
    if pair:
        i, j = pair
        need(ratio > 1 and cohort[j][2] and (i, j) in relations
             and cohort[i][1] == ratio * cohort[j][1], "exact attained lower bound from source pair")
    else:
        need(ratio == 1, "trivial lower bound")

    need(set(role["budgets"]) == {str(factor) for factor in factors}, "complete factor roster")
    for factor, report in role["budgets"].items():
        square = Q(factor)**2
        conflicts = {(i, j) for i, j in relations if cohort[j][2] and cohort[i][1] > square * cohort[j][1]}
        chains = report["chain_cover"]
        rows = [i for chain in chains for i in chain]
        admitted = set(report["admitted_row_witness"])
        need(sorted(rows) == sorted(cohort) and all(chains), "chain partition")
        need(all(edge in conflicts for chain in chains for edge in pairwise(chain)), "strict conflicts along each chain")
        need(admitted <= cohort.keys()
             and all(i not in admitted or j not in admitted for i, j in conflicts), "compatible subset")
        need(len(admitted) == len(chains) == len(report["admitted_row_witness"])
             and report["minimum_excluded_rows"] == len(cohort) - len(chains), "sharp excluded count")
    return len(relations)


def audit(plan, source, marker, saved):
    need(all(saved[k] == v for k, v in marker.items()), "original study metadata")
    sources = raw_rows(source)
    for sheet, rows in sources.items():
        expected = plan["sheets"][sheet]
        need(len(rows) == expected["records"] and sum(v[2] == 0 for v in rows.values()) == expected["runouts"],
             "exact independent cohort")
    roles = {(m, c, r, "snap") for m in sources for c in plan["cohorts"] for r in plan["orderings"]}
    roles |= {(m, "all", r, "magnitude") for m in sources for r in plan["orderings"]}
    roles |= {(m, "fully_reversed", "component_amplitudes", "snap") for m in sources}
    checks = 0
    for row in saved["outcomes"]:
        m, c, r, convention = (row[k] for k in ("material", "cohort", "rule", "near_zero"))
        roles.remove((m, c, r, convention))
        checks += check_role(sources[m], row, Q(plan["axial_zero_band_MPa"]), plan["fixed_discrepancy_factors"])
    need(not roles, "all roles audited")
    return {
        "status": "PASS", "workbook_rows": sum(map(len, sources.values())), "ordered_pair_checks": checks,
        "factor_certificates": 2 * len(saved["outcomes"]), "minimax_certificates": len(saved["outcomes"]),
    }
