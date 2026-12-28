"""Verify pair floors, joint offsets and the continuous five-frame upper witness."""

from fractions import Fraction as Q
from itertools import combinations

from audit_smooth import verify_projection
from check_triple_box_registration import SecondMoments, independent
from run_smooth import digest, need, read


def constraints(cycles, rate_width, error, ranges):
    rows = []
    for i, j in combinations(range(len(cycles)), 2):
        a, b = ranges[f"{i}/{j}"]
        rows.append((i, j, 2*error+(cycles[j]-cycles[i])*rate_width-b))
        rows.append((j, i, 2*error+a))
    return rows


def check_certificate(result, rows, frame_count):
    if "offsets_mm" in result:
        need("negative_cycle_edge_indices" not in result, "one offset certificate type")
        offsets = list(map(Q, result["offsets_mm"]))
        need(len(offsets) == frame_count and offsets[0] == 0 and
             all(offsets[j]-offsets[i] <= bound for i, j, bound in rows), "all ten corrected growth intervals")
        return "attained"
    ids = result["negative_cycle_edge_indices"]
    need(ids and len(ids) == len(set(ids)) and all(type(i) is int and 0 <= i < len(rows) for i in ids),
         "admissible negative-cycle edges")
    cycle = [rows[i] for i in ids]
    need(all(first[1] == after[0] for first, after in zip(cycle, cycle[1:]+cycle[:1], strict=True))
         and sum(e[2] for e in cycle) < 0, "strict negative total around the offset cycle")
    return "infeasible"


def source_pairs(frames, strip, shifts):
    result = {}
    for i, j in combinations(range(len(frames)), 2):
        left, right = strip
        x = {left, right}
        for k in (i, j):
            x.update(p-shifts[k] for p in frames[k].positions if left < p-shifts[k] < right)
        grid = sorted(x)
        heights = [frames[j].at(p+shifts[j])-frames[i].at(p+shifts[i]) for p in grid]
        result[f"{i}/{j}"] = SecondMoments(grid, heights)
    return result


def screened(moment, x, r):
    a, b, c, d = (moment.value_and_integral(x+k*r)[1] for k in (-3, -1, 1, 3))
    height = moment.value_and_integral(x)[0]
    return height-(d-a+3*(b-c))/(2*r)**3


def audit_trial(plan, record, bases, strip, cycles, width, error, r):
    step = Q(plan["screen_step_mm"])
    need(Q(record["half_width_mm"]) == r, "same smoothing half width")
    grid = []
    x = strip[0]
    while x <= strip[1]:
        grid.append(x)
        x += step
    expected = {}
    for key, base in bases.items():
        vals = [screened(base, y, r) for y in grid]
        expected[key] = (min(vals), max(vals))
    saved = {k: tuple(map(Q, v)) for k, v in record["sample_ranges_mm"].items()}
    need(expected == saved, "same exact sampled pair envelopes")
    if record["status"] == "excluded_on_registered_grid":
        need("full_pairs" not in record and check_certificate(record, constraints(cycles, width, error, saved), len(cycles))
             == "infeasible", "valid sample exclusion")
        return 0

    dense = record["full_pairs"]
    need(set(dense) == set(bases), "ten full-strip pair certificates")
    ranges = {}
    cap = Q(0)
    pieces = 0
    for key, base in bases.items():
        i, j = map(int, key.split("/"))
        row = dense[key]
        expected = independent(base, r, (cycles[j]-cycles[i])*width+4*error)
        exact = (Q(row["half_third_derivative_span_per_mm2"]), *map(Q, row["range_mm"]),
                 Q(row["sample_width_mm"]), row["subdivision_depth"], row["pieces"])
        need(expected == exact, "independent quartic pair calculation")
        cap = max(cap, exact[0])
        ranges[key] = exact[1:3]
        pieces += exact[-1]
    status = check_certificate(record, constraints(cycles, width, error, ranges), len(cycles))
    need(Q(record["per_image_cap_per_mm2"]) == cap and record["status"] ==
         ("attained" if status == "attained" else "unresolved_dense_enclosure"), "same continuous outcome")
    return pieces


def audit(plan, lower_plan, frame, pair, marker, path):
    result = read(path)
    frames, cycles, strip, core, radius, width, error, shifts = frame
    need(all(result[k] == v for k, v in marker.items())
         and result["cycles"] == cycles and tuple(map(Q, result["strip_mm"])) == tuple(strip)
         and Q(result["coupon_width_mm_per_cycle"]) == width
         and Q(result["reading_allowance_mm"]) == error, "same registered scientific comparison")
    all_pairs = {(i, j): f"{i}/{j}" for i, j in combinations(range(len(cycles)), 2)}
    lower = result["pair_projections"]
    need(set(lower) == set(all_pairs.values()) and lower["0/1"] == pair["projected"], "same inherited first pair")
    floor = Q(0)
    contrast_pieces = 0
    for (i, j), key in all_pairs.items():
        value, _, pieces = verify_projection(lower_plan, (frames[i], frames[j]), core, radius,
                                             (cycles[j]-cycles[i])*width+4*error, lower[key])
        floor = max(floor, value)
        contrast_pieces += pieces
    widths = list(map(Q, plan["tripled_box_half_widths_mm"]))
    trials = quartics = 0
    feasible = []
    for entry, name in zip(result["shift_candidates"], plan["shift_candidates"], strict=True):
        translation = tuple(map(Q, entry["shifts_mm"]))
        need(entry["name"] == name and translation == tuple(shifts[name])
             and max(map(abs, translation)) <= radius, "registered five-frame alignment candidate")
        records = entry["trials"]
        need(0 < len(records) <= len(widths), "registered width search")
        bases = source_pairs(frames, strip, translation)
        for i, record in enumerate(records):
            quartics += audit_trial(plan, record, bases, strip, cycles, width, error, widths[i])
            trials += 1
            if record["status"] == "attained":
                need(i == len(records)-1, "first attaining width preserved")
                feasible.append((Q(record["per_image_cap_per_mm2"]), name))
        need(len(records) == len(widths) or records[-1]["status"] == "attained", "registered stopping rule")
    best = min(feasible) if feasible else None
    a, b = result["joint_minimum_per_mm2"]
    need(Q(a) == floor and (None if b is None else Q(b)) == (None if best is None else best[0])
         and result["best_candidate"] == (None if best is None else best[1]), "same verified joint enclosure")
    return {"status": "PASS", "study_sha256": digest(path), "image_frames": len(cycles),
            "pair_projections": len(all_pairs), "contrast_pieces": contrast_pieces,
            "witness_candidates_checked": trials, "continuous_quartic_pieces_checked": quartics,
            "joint_feasible_candidates": len(feasible)}
