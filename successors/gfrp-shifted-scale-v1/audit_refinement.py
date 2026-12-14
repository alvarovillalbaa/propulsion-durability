"""Check the covering proof independently against the full front ordinates."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
import sys

from run_refinement import admit, arguments, bind, encode, need, previous, saved
import audit_scale
from audit import rectangle


def check(context, result):
    plan, inputs, prior, name, cycles, pair = context
    inherited = inputs[1]
    _, _, strip, radius, _ = inherited
    frames = previous.source_frames(inherited, name, cycles)
    leaves = result["leaves"]
    paths = sorted(leaves)
    count = Counter()
    need(result["status"] == "PASS" and result["specimen"] == name and result["cycles"] == cycles,
         "same first interval and fitting model")
    need(all(set(k) <= {"0", "1"} for k in paths) and
         sum(Q(1, 2**len(k)) for k in paths) == 1 and
         all(not b.startswith(a) for a, b in pairwise(paths)),
         "exact disjoint partition of the full independent shift domain")
    need(all(any(k.startswith(p) for p in pair["leaves"]) for k in paths),
         "refinement of the audited parent partition")
    splits = len(leaves) - len(pair["leaves"])
    need(splits == result["splits"] and 0 <= splits <= plan["maximum_additional_rectangle_splits"],
         "registered split budget")

    def at_center(path):
        shifts = tuple((a + b) / 2 for a, b in rectangle(radius, path))
        return previous.probe_id(name, cycles, shifts, False), shifts

    coordinates = dict(at_center(k[:i]) for k in paths for i in range(len(k) + 1))
    fresh = result["new_probes"]
    refused = result["refusals"]
    need(not set(fresh) & set(refused) and
         set(fresh) | set(refused) == coordinates.keys() - prior["probes"].keys() and
         len(fresh) + len(refused) == 2 * splits, "every new rectangle center accounted for")
    audit_scale.decode = lambda key: (name, cycles, coordinates[key], False)
    for key, proof in fresh.items():
        need(tuple(map(Q, proof["shifts_mm"])) == coordinates[key], "canonical exact probe coordinates")
        audit_scale.verify_probe(inputs, key, proof, count)

    for path, leaf in leaves.items():
        key = leaf["probe"]
        need(any(at_center(path[:i])[0] == key for i in range(len(path) + 1)),
             "supporting probe belongs to the rectangle or an ancestor")
        proof = fresh[key] if key in fresh else prior["probes"][key]
        dual = proof["dual"]
        unit = sum(Q(w) for row, w in dual if row.startswith("s"))
        unit -= sum(Q(w) for row, w in dual if row == "r:max")
        need(unit == 1, "normalized scale-radius dual")
        terms = audit_scale.minima_independent(frames, strip, rectangle(radius, path), dual, count)
        reported = Q(leaf["lower_radius"])
        a = sum(max(m, 0) for m in terms)
        b = sum(max(-m, 0) for m in terms)
        excess = Q(proof["point"]["r"]) + (1 - reported) * a - (1 + reported) * b
        need(list(map(Q, leaf["scale_column_minima"])) == terms and
             0 <= reported <= 1 and (excess == reported or reported == 0 and excess <= 0),
             "exact limiting inequality from the original profile knots")
        count["continuous_rectangles_checked"] += 1

    lower = max(Q(pair["lower_radius"]), min(Q(l["lower_radius"]) for l in leaves.values()))
    upper, top = min([(Q(pair["upper_radius"]), pair["upper_probe"])] +
                     [(Q(p["point"]["r"]), k) for k, p in fresh.items()])
    if top not in fresh:
        key = pair["upper_probe"]
        need(key == top and Q(prior["probes"][key]["point"]["r"]) == upper,
             "inherited attaining primal witness")
    met = upper - lower <= Q(plan["target_bracket_width"])
    need(0 <= lower == Q(result["lower_radius"]) <= upper == Q(result["upper_radius"]) <= 1 and
         top == result["upper_probe"] and met == result["target_met"] and
         (met or splits == plan["maximum_additional_rectangle_splits"]),
         "audited attained enclosure and stopping decision")
    older_joint = prior["joint"]["with_independent_shifts"]
    joint = result["joint"]
    need(Q(joint["lower_radius"]) == max(Q(older_joint["lower_radius"]), lower) <=
         Q(joint["upper_radius"]) == Q(older_joint["upper_radius"]),
         "pair necessity and inherited joint upper witness")
    return {"status": "PASS", **count, "target_met": met, "center_refusals": len(refused)}


if __name__ == "__main__":
    args = arguments(False)
    context, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    result = saved(marker, args.study_sha256)
    need(all(result[k] == v for k, v in marker.items()), "matching first capture identity")
    sys.stdout.buffer.write(encode(check(context, result) |
                                  {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}))
