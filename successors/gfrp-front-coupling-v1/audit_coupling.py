"""Rebuild boundary certificates and independently project each clock path."""

from bisect import bisect_right
from fractions import Fraction as Q
from itertools import pairwise, product

from audit_history import archive, at, verify_fit as verify_endpoint
from audit_retiming import reconstructed_grid, verify_fit as verify_edge
from fronts import require


def project(old, new, rate):
    a, p, left, right = old
    b, q, lo, hi = new
    x0, y0 = (p, Q(0)) if a == 0 else (Q(0), p)
    x1, y1 = (q, Q(0)) if b == 0 else (Q(0), q)
    constraints = [(1, 0), (0, 1)]
    if rate is not None:
        constraints.extend(((rate, -1), (-1, rate)))
    rows = [(u if a == 1 else v, -u if b == 1 else -v, u * (x1 - x0) + v * (y1 - y0))
            for u, v in constraints]
    rows.extend(((1, 0, right), (-1, 0, -left)))
    # Eliminate the incoming variable by combining its lower and upper rows.
    alone = [(d, rhs) for c, d, rhs in rows if c == 0]
    for cu, du, bu in rows:
        for cl, dl, bl in rows:
            if cu > 0 > cl:
                alone.append((cu * dl - cl * du, cu * bl - cl * bu))
    for d, rhs in alone:
        if d > 0:
            hi = min(hi, rhs / d)
        elif d < 0:
            lo = max(lo, rhs / d)
        elif rhs < 0:
            return None
    return (b, q, lo, hi) if lo <= hi else None


def independent_paths(ticks, edges, rate):
    count = accepted = 0
    for axes in product((0, 1), repeat=len(ticks[0]) + len(ticks[1]) - 4):
        if axes.count(0) != len(ticks[0]) - 2:
            continue
        count += 1
        crossed = [0, 0]
        prev = (0, Q(0), Q(0), Q(0))
        for axis in axes:
            crossed[axis] += 1
            edge = edges.get(f"{axis}:{crossed[axis]}:{crossed[1 - axis]}")
            prev = None if edge is None else project(prev, edge, rate)
            if prev is None:
                break
        if prev is not None and project(prev, (0, Q(1), Q(1), Q(1)), rate) is not None:
            accepted += 1
    return count, accepted


def check_edges(curves, old, current, ticks, window, phase, limits, settings):
    records = current["tolerance_test"]["edges"]
    cap = Q(current["lower_mm"])
    origin, scale = Q(settings["tilt_origin_mm"]), Q(settings["tilt_report_baseline_mm"])
    checked = {}
    num_minimum = num_extrema = knots_checked = 0
    used = set()
    for axis, key in enumerate(("DEM_03_to_DEM_04", "DEM_04_to_DEM_03")):
        parent = old[window][key][phase]
        for i, frame in enumerate(parent["source_frames"][1:-1], 1):
            for j, info in enumerate(parent["segment_fits"][i]):
                name = f"{axis}:{i}:{j}"
                used.add(name)
                edge = records[name]
                local = reconstructed_grid(curves, info["target_interval"], frame, limits, origin, scale)
                _, minimum = verify_edge(local, info["fit"])
                require(minimum == Q(edge["edge_minimum_mm"]), "same certified edge minimum")
                num_minimum += 1
                knots_checked += len(local)
                if minimum > cap:
                    require(edge["status"] == "empty", "exact minimum excludes this edge")
                elif edge["status"] != "interval":
                    require(edge["status"] == "unresolved", "preserve a failed edge fit")
                else:
                    lo, _ = verify_edge(local, edge["forward"], cap=cap)
                    rev = [(u, d + g, -g) for u, d, g in local]
                    reverse, _ = verify_edge(rev, edge["reversed"], cap=cap)
                    hi = 1 - reverse
                    require(0 <= lo <= hi <= 1 and (lo, hi) == tuple(map(Q, edge["weights"])),
                            "dual endpoints bound the whole projected edge")
                    p, q = ticks[1 - axis][j:j + 2]
                    checked[name] = axis, ticks[axis][i], p + (q - p) * lo, p + (q - p) * hi
                    num_extrema += 2
                    knots_checked += 2 * len(local)
    require(used == set(records), "all internal boundaries considered")
    return checked, (num_minimum, num_extrema, knots_checked)


def footprint(curves, i, j, limits, origin):
    lo, hi = map(Q, limits)
    P, R = curves[i], curves[j]
    coords = sorted({lo, hi} | {u for pair in (P, R) for u in pair[0] if lo < u < hi})
    return {u - origin: at(R, u) - at(P, u) for u in coords}


def rate_requirements(ticks, edges):
    gates = {}
    for axis in (0, 1):
        for i, knot in enumerate(ticks[axis][1:-1], 1):
            candidates = []
            for key, (_, _, a, b) in edges.items():
                if tuple(map(int, key.split(":")[:2])) != (axis, i):
                    continue
                if a <= knot <= b:
                    candidates.append(Q(1))
                elif b < knot and b > 0:
                    candidates.append(max(knot / b, (1 - b) / (1 - knot)))
                elif a > knot and a < 1:
                    candidates.append(max(a / knot, (1 - knot) / (1 - a)))
            gates[f"{axis}:{i}"] = min(candidates, default=None)
    return gates


def check_route(path, ticks, edges, rate=None):
    coords = [tuple(map(Q, row)) for row in path["nodes"]]
    require(coords[0] == (0, 0) and coords[-1] == (1, 1), "both phase boundaries paired")
    require(len(path["edges"]) == len(coords) - 2 == sum(map(len, ticks)) - 4,
            "all mandatory lines crossed")
    require({tuple(key.split(":")[:2]) for key in path["edges"]}
            == {(str(axis), str(i)) for axis in (0, 1) for i in range(1, len(ticks[axis]) - 1)},
            "one crossing for every interior checkpoint line")
    for key, (x, y) in zip(path["edges"], coords[1:-1], strict=True):
        axis, fixed, lo, hi = edges[key]
        p = x, y
        require(p[axis] == fixed and lo <= p[1 - axis] <= hi, "path uses certified boundary intervals")
    attained = Q(1)
    for (a, b), (c, d) in pairwise(coords):
        require(a <= c and b <= d and not any(a < x < c for x in ticks[0])
                and not any(b < y < d for y in ticks[1]), "each link stays in one forward grid cell")
        if rate is not None and (a, b) != (c, d):
            dx, dy = c - a, d - b
            require(dx > 0 and dy > 0 and max(dx / dy, dy / dx) <= rate, "strict reciprocal clock rate")
            attained = max(attained, dx / dy, dy / dx)
    return coords, attained


def check_paired_profiles(curves, frame_ids, limits, ticks, coords, path, cap, origin, scale):
    # Endpoint and midpoint checks use a different geometry path from each LP.
    corrections = [tuple(map(Q, pair)) for pair in path["affine_corrections"]]
    require(len(corrections) == len(coords), "one continuous correction per node")
    tested = 0
    for (a, b), (s, t) in zip(pairwise(coords), pairwise(corrections), strict=True):
        for lam in (Q(0), Q(1, 2), Q(1)):
            blend = tuple((1 - lam) * u + lam * v for u, v in zip(a, b, strict=True))
            offset, tilt = ((1 - lam) * u + lam * v for u, v in zip(s, t, strict=True))
            profiles = []
            for axis, clock in enumerate(blend):
                knots = ticks[axis]
                i = min(bisect_right(knots, clock) - 1, len(knots) - 2)
                weight = (clock - knots[i]) / (knots[i + 1] - knots[i])
                ids = frame_ids[axis]
                profiles.append((curves[ids[i]], curves[ids[i + 1]], weight))
            left, right = map(Q, limits)
            grid = {left, right} | {u for A, B, _ in profiles for P in (A, B) for u in P[0] if left < u < right}
            for u in grid:
                x, y = ((1 - w) * at(A, u) + w * at(B, u) for A, B, w in profiles)
                require(abs(y - x - offset - tilt * (u - origin) / scale) <= cap,
                        "continuous correction checked against independent interpolation")
            tested += len(grid)
    return tested


def audit(benchmark, parent, old, _science, frames, history, prior, result, marker):
    require(all(result[key] == v for key, v in marker.items()), "same frozen coupling identity")
    identities, curves, source_rows = archive(benchmark, old)
    require(identities == frames == result["frames"], "same complete archive")
    spectra = old["shape_windows_mm"]
    require(result["windows"].keys() == spectra.keys(), "both transverse windows")
    summary = {}
    sharp = extrema = knots_checked = geometry_checks = route_checks = 0
    for window, limits in spectra.items():
        rows = result["windows"][window]
        require(rows.keys() == old["phases"].keys(), "both load phases")
        summary[window] = {}
        for phase, (first, last) in old["phases"].items():
            groups = tuple(tuple(i for i, f in enumerate(frames) if f[0] == axis)[first:last] for axis in (0, 1))
            cycles = [[frames[i][1] for i in ids] for ids in groups]
            ticks = tuple(tuple(Q(x - x0, seq[-1] - x0) for x in seq) for seq in cycles for x0 in [seq[0]])
            row = rows[phase]
            fitted = history["windows"][window]["individual"]
            ends = []
            for i in (first, last - 1):
                key = f"checkpoint_{i+1}"
                p, q = (group[i - first] for group in groups)
                data = footprint(curves, p, q, limits, Q(parent["tilt_origin_mm"]))
                verify_endpoint({key: data}, [key], fitted[key], Q(parent["tilt_report_baseline_mm"]))
                ends.append(Q(fitted[key]["halfwidth_mm"]))
            inherited = prior["windows"][window]
            lower = max(*ends, *(Q(x[phase]["standalone_lower_mm"]) for x in inherited.values()))
            ordinal = max(Q(fitted[f"checkpoint_{i+1}"]["halfwidth_mm"]) for i in range(first, last))
            require(lower == Q(row["lower_mm"]) == Q(row["tolerance_test"]["cap_mm"])
                    and ordinal == Q(row["ordinal_upper_mm"]), "same archived endpoint and directional bounds")
            edges, counts = check_edges(curves, prior["windows"], row, ticks, window, phase, limits, parent)
            sharp += counts[0]
            extrema += counts[1]
            knots_checked += counts[2]
            n, full = independent_paths(ticks, edges, None)
            route_checks += n
            if row["status"] != "exact":
                require(row["status"] == "unresolved" and row["tolerance_test"]["status"] != "reachable",
                        "unresolved feasibility retained")
                summary[window][phase] = {"status": "unresolved"}
                continue
            require(full > 0 and row["tolerance_test"]["status"] == "reachable"
                    and Q(row["certified_upper_mm"]) == lower, "exact continuous residual")
            check_route(row["tolerance_test"]["free_path"], ticks, edges)
            clock = row["clock"]
            gates = rate_requirements(ticks, edges)
            require({key: None if value is None else Q(value) for key, value in clock["crossing_rate_lowers"].items()} == gates,
                    "same necessary rate on each mandatory line")
            if clock["status"] != "exact":
                summary[window][phase] = {"status": "exact_residual", "clock": clock["status"]}
                continue
            rate = max(gates.values())
            require(rate == Q(clock["rate_lower"]) == Q(clock["rate_upper"]), "same exact minimum reciprocal rate")
            n, admissible = independent_paths(ticks, edges, rate)
            route_checks += n
            n, unchanged = independent_paths(ticks, edges, Q(1))
            route_checks += n
            require(admissible > 0 and bool(unchanged) == (rate == 1), "independent route decisions at the two rates")
            coords, attained = check_route(clock["witness"], ticks, edges, rate)
            lag = max(abs(x - y) for x, y in coords)
            require(attained == rate == Q(clock["witness"]["attained_rate"])
                    and lag == Q(clock["witness"]["maximum_normalized_clock_offset"]), "exact achieved rate and lag")
            geometry_checks += check_paired_profiles(curves, groups, limits, ticks, coords, clock["witness"], lower,
                                                     Q(parent["tilt_origin_mm"]), Q(parent["tilt_report_baseline_mm"]))
            summary[window][phase] = {"status": "exact", "halfwidth_mm": lower, "minimum_rate_factor": rate,
                                      "witness_maximum_normalized_clock_offset": lag}
    return {"status": "PASS", "source_rows": source_rows, "reused_edge_optima": sharp,
            "new_boundary_extrema": extrema, "boundary_knot_checks": knots_checked,
            "path_knot_checks": geometry_checks, "independent_route_decisions": route_checks, "summary": summary}
