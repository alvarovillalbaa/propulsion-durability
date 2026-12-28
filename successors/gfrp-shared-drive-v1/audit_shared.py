"""Check the global infima with literal rows and joint graph inequalities."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

from run_shared import admit, bind, donor_sets, encode, measurements, need, recorded
from audit_drive import bounds_at, literal_rows
from audit_offsets import cell_pairs, cycle_indices, read_rates, viable


def chain_cycles(lower, upper, chain, radius):
    origin = len(chain.clearances)
    arcs = {}
    for i, c in enumerate(chain.clearances):
        arcs[origin, i] = [(radius, radius, "radius"), (c, c, "edge")]
        arcs[i, origin] = [(radius, radius, "radius")]
    for i, ((a, b), n) in enumerate(zip(chain.observed, chain.spans, strict=True)):
        arcs[i, i + 1] = [(*(n * (v - b) for v in upper), "")]
        arcs[i + 1, i] = [(*(n * (a - v) for v in lower), "")]
    for cycle in cycle_indices(arcs, origin + 1):
        tags = {flag for _, _, flag in cycle}
        yield sum(a for a, _, _ in cycle), sum(b for _, b, _ in cycle), tags


def fits_width(lower, upper, chains):
    widest = max(b - a for chain in chains.values() for a, b in chain.observed)
    return max(u - l for l, u in zip(lower, upper, strict=True)) >= widest


def certificates(cells, chains, radius):
    closed = strict = smaller = False
    for lower, upper in cells:
        if not fits_width(lower, upper, chains):
            continue
        cycles = [item for chain in chains.values() for item in chain_cycles(lower, upper, chain, radius)]
        if not viable((a, b, False) for a, b, _ in cycles):
            continue
        closed = True
        strict |= viable((a, b, "edge" in tags) for a, b, tags in cycles)
        smaller |= viable((a, b, "radius" in tags) for a, b, tags in cycles)
    return closed, strict, not smaller


def verify_witness(card, chains, rates, centers, width, shared_energy=None):
    radius = Q(card["radius_mm"])
    need(set(card["chains"]) == set(chains), "reported witness covers every selected front")
    fits = []
    for name, witness in card["chains"].items():
        geometry = chains[name]
        offsets = list(map(Q, witness["frame_offsets_mm"]))
        energy = Q(witness["energy_J_m2"])
        need(shared_energy is None or energy == shared_energy, "same energy across chains")
        need(Q(witness["radius_mm"]) == radius and max(map(abs, offsets)) <= radius, "bounded axial offsets")
        clearances = [c - v for c, v in zip(geometry.clearances, offsets, strict=True)]
        need(encode(clearances) == encode(witness["remaining_edge_clearance_mm"]) and min(clearances) >= 0,
             "literal remaining edge clearance")
        fits.append(min(clearances) > 0)
        need(witness["attained"] == fits[-1], "strictness of each witness")
        lower, upper = bounds_at(centers, rates, width, energy)
        for (a, b), n, (start, end), values in zip(
                geometry.observed, geometry.spans, pairwise(offsets), witness["corrected_rate_bounds_mm_per_cycle"], strict=True):
            delta = (end - start) / n
            need((a + delta, b + delta) == tuple(map(Q, values)) and lower <= a + delta <= b + delta <= upper,
                 "corrected whole-strip range in literal donor envelope")
    need(card["attained"] == all(fits), "strictness of all witnesses")
    return radius


def verify_optimum(card, cells, chains, tracks, centers, width):
    if card is None:
        need(not any(fits_width(a, b, chains) for a, b in cells), "no compatible spatial width")
        return
    radius = verify_witness(card, chains, tracks, centers, width, Q(card["energy_J_m2"]))
    need(certificates(cells, chains, radius) == (True, card["attained"], True),
         "exact joint radius and open edge certificate")


def audit(result, groups, rates, centers, width):
    pair_count = 0
    for label, tracks in donor_sets(rates):
        cells = list(cell_pairs(tracks, centers, width))
        pair_count += len(cells)
        arm = result["arms"][label]
        need(arm["included_coupons"] == sorted(tracks), "only the registered donor removed")
        verify_optimum(arm["shared_energy"], cells, groups, tracks, centers, width)
        own = arm["individual_minima"]
        for specimen, geometry in groups.items():
            verify_optimum(own[specimen], cells, {specimen: geometry}, tracks, centers, width)
        separate = arm["separate_energies"]
        if any(v is None for v in own.values()):
            need(separate is None, "own energy fails for at least one specimen")
            continue
        radius = verify_witness(separate, groups, tracks, centers, width)
        need(radius == max(Q(v["radius_mm"]) for v in own.values()), "exact independent-energy radius")
        attainment = all(certificates(cells, {name: g}, radius)[1] for name, g in groups.items())
        need(attainment == separate["attained"], "strict feasibility of both independent coordinates")
    return pair_count


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    inputs, strip, predecessor, expected = bind()
    marker = admit(expected, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    groups, detail = measurements(inputs, strip, literal_rows)
    rates, centers, width, rows = read_rates(inputs[2])
    need(result["study"] == marker["study"] and result["freeze_sha256"] == marker["freeze_sha256"]
         and encode(detail) == encode(result["chains"])
         and encode(centers) == encode(result["energy_centers_J_m2"])
         and result["nominal_strip_mm"] == strip["nominal_strip_mm"], "literal source and geometry parity")
    reference = result["arms"]["all"]["individual_minima"]["DEM_04"]
    need(reference["radius_mm"] == predecessor["before_edge"]["radius_mm"]
         and reference["attained"] == predecessor["before_edge"]["attained"], "inherited DEM_04 reference reproduced")
    count = audit(result, groups, rates, centers, width)
    print(encode({"status": "PASS", "study_sha256": args.study_sha256, "coupon_rows_checked": rows,
                  "coupon_medians_checked": sum(len(r) for r in rates.values()),
                  "front_rows_checked": sum(r["front_rows"] for r in detail.values()), "frames_checked": 5,
                  "merged_strip_knots_checked": sum(r["merged_strip_knots"] for r in detail.values()),
                  "coupon_pair_cells_across_donor_arms": count, "minimum_radius_models_checked": 18,
                  "separate_energy_checks": 6}).decode(), end="")


if __name__ == "__main__":
    main()
