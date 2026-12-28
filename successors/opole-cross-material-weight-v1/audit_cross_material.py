"""Check donor optima and recipient life bounds from literal workbook rows."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product

from run_cross_material import ARMS, DOMAIN, need, summarize
from audit_mean_weight import active, check_forecasts, checked_ranges, literal_relation
from audit_program_transfer import literal_programme, raw_rows


def required_factor(train, relations, weight):
    factor = Q(1)
    for (i, (_, n, _)), (j, (_, m, failed)) in product(train.items(), repeat=2):
        if failed and n > m and active(relations, i, j, weight):
            factor = max(factor, n/m)
    return factor


def audit(prior, original, source, baseline, archived, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()), "same pinned result identity")
    zero = Q(original["axial_zero_band_MPa"])
    literal = raw_rows(source)
    need(literal.keys() == saved["folds"].keys(), "complete material census")
    data = {}
    counts = Counter()
    for material, rows in literal.items():
        groups = defaultdict(dict)
        for i, row in rows.items():
            groups[literal_programme(row[0], zero, prior)][i] = row
        need(groups.keys() == saved["folds"][material].keys(), "literal programme partition")
        relations = {(i, j): span for i, j in product(rows, repeat=2)
                     if (span := literal_relation(rows[i][0], rows[j][0], zero, DOMAIN)) is not None}
        data[material] = groups, relations
        counts["literal_source_rows"] += len(rows)
        counts["literal_runouts"] += sum(not row[2] for row in rows.values())
        counts["order_intervals_checked"] += len(relations)

    for material, (groups, relations) in data.items():
        donor_material, = data.keys()-{material}
        donors, donor_relations = data[donor_material]
        width_control = Counter()
        for family, held in groups.items():
            fold = saved["folds"][material][family]
            train = {i: row for i, row in literal[material].items() if i not in held}
            removed = donors.get(family, {})
            donor_train = {i: row for i, row in literal[donor_material].items() if i not in removed}
            card = fold["donor_fit"]
            need(card["material"] == donor_material and card["training_rows"] == len(donor_train)
                 and card["excluded_donor_rows"] == len(removed), "same-programme donor removal")
            _, _, borrow, _ = checked_ranges(donor_relations, donor_train, card, DOMAIN)
            same = archived["folds"][material][family]["runouts_retained"]
            k, _, local, amplitude = checked_ranges(relations, train, same, DOMAIN)
            need(Q(fold["recipient_weight"]) == local, "recipient-only coefficient control")
            donor_factor = required_factor(train, relations, borrow)
            roles = fold["roles"]
            need(set(roles) == set(ARMS), "all paired comparison arms present")
            for name, weight, factor in zip(ARMS, (local, borrow, Q(0)), (k, donor_factor, amplitude), strict=True):
                result = roles[name]
                need(Q(result["factor_squared"]) == factor, "exact recipient fit at the designated coefficient")
                check_forecasts(held, train, relations, factor, weight, result, counts)
            need(roles["amplitude"] == baseline["folds"][material][family]["component_amplitudes"]["arms"]["runouts_retained"],
                 "verified amplitude-only comparator")
            for rec, donor in zip(roles["recipient"]["heldouts"], roles["donor"]["heldouts"], strict=True):
                if rec["event"] and rec["support"] == donor["support"] == "two_sided":
                    a = donor_factor*Q(donor["upper_anchor"][1])*Q(rec["lower_anchor"][1])
                    b = k*Q(rec["upper_anchor"][1])*Q(donor["lower_anchor"][1])
                    label = "donor_narrower" if a < b else "donor_wider" if a > b else "donor_equal_width"
                    width_control[label] += 1
                    counts["paired_widths_checked"] += 1
            counts["donor_optima_checked"] += 1
            counts["recipient_optima_checked"] += 1
        matched = saved["summary"][material]["matched"]
        need(all(matched.get(name, 0) == width_control[name] for name in ("donor_narrower", "donor_equal_width", "donor_wider")),
             "paired widths agree with literal cross products")
    need(counts["literal_source_rows"] == 300 and counts["literal_runouts"] == 14 and counts["donor_optima_checked"] == 23,
         "complete study census")
    need(saved["summary"] == summarize(saved["folds"]), "same pooled summaries from audited case data")
    return {"status": "PASS", "counts": counts}
