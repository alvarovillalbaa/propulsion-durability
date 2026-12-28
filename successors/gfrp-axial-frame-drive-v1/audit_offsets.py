"""Audit global offset limits with the literal data and graph cycles."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise, permutations, product

from run_offsets import admit, bind, encode, measurements, need, recorded
from audit_drive import audit_input, bounds_at, literal_rows
from run_cleaned import PublisherText


def cycle_indices(edges, size):
    for length in range(2, size + 1):
        for ring in permutations(range(size), length):
            if ring[0] != min(ring):
                continue
            choices = [edges.get(arc, ()) for arc in pairwise((*ring, ring[0]))]
            yield from product(*choices)


def viable(inequalities):
    lo, hi = Q(0), Q(1)
    strict = []
    for a, b, opened in inequalities:
        if a == b:
            if a < 0 or (opened and a == 0):
                return False
            continue
        root = Q(-a, b - a)
        if a < b:
            lo = max(lo, root)
        else:
            hi = min(hi, root)
        if lo > hi:
            return False
        if opened:
            strict.append(root)
    return lo < hi or lo not in strict


def feasible_on_cell(lower, upper, observed, spans, radius, clearances, *, open_radius, open_edge):
    size = len(observed) + 1
    origin = size
    edges = {}
    for i in range(size):
        edges[origin, i] = [(radius, radius, open_radius)]
        edges[i, origin] = [(radius, radius, open_radius)]
        if clearances is not None:
            c = clearances[i]
            edges[origin, i].append((c, c, open_edge))
    for i, ((lo, hi), n) in enumerate(zip(observed, spans, strict=True)):
        edges[i, i + 1] = [(*(n * (v - hi) for v in upper), False)]
        edges[i + 1, i] = [(*(n * (lo - v) for v in lower), False)]
    return viable((sum(a for a, _, _ in cycle), sum(b for _, b, _ in cycle), any(c for _, _, c in cycle))
                  for cycle in cycle_indices(edges, size + 1))


def cell_pairs(rates, energy_centers, width):
    coarse = [(g, g) for g in energy_centers]
    coarse += [(a, b) for a, b in pairwise(energy_centers) if b - a == width]
    for a, b in coarse:
        tracks = [(c[a], c[b]) for c in rates.values()]
        yield from product(tracks, repeat=2)


def read_rates(source):
    original, settings = source["coupon"], source["plan"]
    width = source["width"]
    origin = Q(settings["energy_min_J_m2"])
    rates = {}
    rows = 0
    for name, path in source["tapes"].items():
        total, bins = audit_input(PublisherText(path), original["coupons"][name], settings)
        rows += total
        rates[name] = {origin + (i + Q(1, 2)) * width: Q(bins[i][1]) for i in original["cohort_bins"]}
    centers = tuple(g for g in sorted(next(iter(rates.values()))) if all(r[g] > 0 for r in rates.values()))
    need(rates == source["rates"] and centers == source["centers"], "original coupon medians and support")
    return rates, centers, width, rows


def verify_witness(result, source, observed, spans, clearances, guard):
    rates, centers, width = source
    energy = Q(result["energy_J_m2"])
    radius = Q(result["radius_mm"])
    offsets = list(map(Q, result["frame_offsets_mm"]))
    need(max(map(abs, offsets)) == radius, "exact absolute witness radius")
    low, high = bounds_at(centers, rates, width, energy)
    remaining = [c - offset for c, offset in zip(clearances, offsets, strict=True)]
    need(encode(remaining) == encode(result["remaining_edge_clearance_mm"]), "exact corrected edge clearances")
    need(not guard or min(remaining) >= 0, "closed edge guard")
    need(result["attained"] == (not guard or min(remaining) > 0), "witness strictness matches result")
    for (x, y), n, (a, b), recorded_rates in zip(pairwise(offsets), spans, observed,
                                                result["corrected_rate_bounds_mm_per_cycle"], strict=True):
        correction = (y - x) / n
        need((a + correction, b + correction) == tuple(map(Q, recorded_rates))
             and low <= a + correction <= b + correction <= high, "entire corrected strip fits the envelope")
    return radius


def certify(cells, observed, spans, radius, clearances):
    smaller = closed = strict = False
    for lower, upper in cells:
        closed |= feasible_on_cell(lower, upper, observed, spans, radius, clearances, open_radius=False, open_edge=False)
        strict |= feasible_on_cell(lower, upper, observed, spans, radius, clearances, open_radius=False, open_edge=True)
        smaller |= feasible_on_cell(lower, upper, observed, spans, radius, clearances, open_radius=True, open_edge=False)
    return closed, strict, not smaller


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    inputs, prior, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    cycles, spans, clearance, observed, front_rows, knots = measurements(inputs, prior, literal_rows)
    need(saved["cycles"] == list(cycles) and saved["front_rows"] == front_rows and saved["merged_strip_knots"] == knots
         and encode(clearance) == encode(saved["minimum_uncorrected_edge_clearances_mm"])
         and encode(observed) == encode(saved["observed_rate_bounds_mm_per_cycle"]), "literal geometry and rates")
    rates, centers, width, coupon_rows = read_rates(inputs[2])
    source = (rates, centers, width)
    cells = list(cell_pairs(*source))
    for guard, key in ((False, "unrestricted_axial"), (True, "before_edge")):
        witness = saved[key]
        radius = verify_witness(witness, source, observed, spans, clearance, guard)
        certificate = certify(cells, observed, spans, radius, clearance if guard else None)
        need(certificate == (True, witness["attained"], True), "global graph exclusion and exact attainment")
        inherited = prior["joint_pre_edge"]["DEM_04"]["best_uniform_rate_correction"]
        rate = Q(inherited["signed_mm_per_cycle"])
        drift = saved["inherited_constant_rate_correction"]
        check = drift[key]
        radius = verify_witness(check, source, observed, spans, clearance, guard)
        need(Q(drift["rate_mm_per_cycle"]) == rate and check["energy_J_m2"] == inherited["energy_J_m2"],
             "original uniform-rate witness")
        positions = [0, spans[0] * rate, sum(spans) * rate]
        # Offsets now have the form intercept + position at each frame.
        lowest = -radius - min(positions)
        cap = radius - max(positions)
        if guard:
            edge_cap = min(c - p for c, p in zip(clearance, positions, strict=True))
            cap = min(cap, edge_cap)
        need(lowest == cap and list(map(Q, check["frame_offsets_mm"])) == [lowest + p for p in positions],
             "exact intercept optimum for the inherited constant rate")
    print(encode({"status": "PASS", "study_sha256": args.study_sha256, "front_rows_checked": front_rows,
                  "merged_strip_knots_checked": knots, "coupon_rows_checked": coupon_rows,
                  "coupon_medians_checked": sum(len(row) for row in rates.values()),
                  "coupon_pair_cells_per_model": len(cells), "global_limits_checked": 2,
                  "inherited_drift_limits_checked": 2}).decode(), end="")


if __name__ == "__main__":
    main()
