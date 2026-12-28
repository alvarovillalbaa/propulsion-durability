"""Reconstruct certified feasible intervals on the shared-clock grid."""

from fractions import Fraction as Q

from coupling import boundaries, edge_records, reach, clock_fit, witness_rate
from fit import solve
from run_retiming import knots


def direction_rows(parent, window, phase):
    pair = parent["windows"][window]
    return tuple(pair[name][phase] for name in ("DEM_03_to_DEM_04", "DEM_04_to_DEM_03"))


def endpoints(history, window, first, last):
    paired = history["windows"][window]["individual"]
    keys = [f"checkpoint_{i+1}" for i in (first, last - 1)]
    return [paired[key] for key in keys]


def tolerance_floors(row, paired):
    ends = [Q(fit["halfwidth_mm"]) for fit in paired]
    return max(*ends, *(Q(x["standalone_lower_mm"]) for x in row)), Q(row[0]["ordinal_bound_mm"])


def interval_fit(settings, grid, cap, minimum):
    if minimum > cap:
        return {"status": "empty", "edge_minimum_mm": minimum}
    time_reversed = [(u, d + g, -g) for u, d, g in grid]
    start = solve(settings, grid, cap=cap)
    end = solve(settings, time_reversed, cap=cap)
    raw = {"edge_minimum_mm": minimum, "forward": start, "reversed": end}
    if any(fit["status"] != "certified" for fit in (start, end)):
        return raw | {"status": "unresolved"}
    return raw | {"status": "interval", "weights": [start["point"]["weight"], 1 - end["point"]["weight"]]}


def test_tolerance(parent, row, cuts, cap, ticks):
    origin, scale = Q(parent["tilt_origin_mm"]), Q(parent["tilt_report_baseline_mm"])
    records = {}
    for key, _, _, _, source, entry in edge_records(row):
        a, b = entry["target_interval"]
        grid = knots(cuts[source], cuts[a], cuts[b], origin, scale)
        records[key] = interval_fit(parent, grid, cap, Q(entry["fit"]["point"]["error"]))
    data = {"cap_mm": cap, "edges": records}
    if any(edge["status"] == "unresolved" for edge in records.values()):
        return data | {"status": "unresolved"}
    active = boundaries(ticks, records)
    path = reach(ticks, active)
    if path is None:
        return data | {"status": "excluded"}
    return data | {"status": "reachable", "free_path": path}


def correction_bounds(endpoints_fits):
    corrections = []
    for fit in endpoints_fits:
        row = next(iter(fit["pairs"].values()))
        corrections.append([Q(row["offset_mm"]), Q(fit["edge_tilt_mm"])])
    return corrections


def correction_at(edge, w, sign):
    values = []
    for key in ("forward", "reversed"):
        point = edge[key]["point"]
        values.append([Q(point[f"{field}_positive"]) - Q(point[f"{field}_negative"])
                       for field in ("offset", "tilt")])
    lo, hi = edge["weights"]
    mix = (w - lo) / (hi - lo) if lo != hi else Q(0)
    return [sign * (a + mix * (b - a)) for a, b in zip(*values, strict=True)]


def add_corrections(chosen, ticks, tests, paired):
    path = chosen["witness"]
    start, end = correction_bounds(paired)
    corrections = [start]
    for key, node in zip(path["edges"], path["nodes"][1:-1], strict=True):
        axis, _, j = map(int, key.split(":"))
        start_time, end_time = ticks[1 - axis][j:j + 2]
        weight = (node[1 - axis] - start_time) / (end_time - start_time)
        corrections.append(correction_at(tests[key], weight, 1 if axis == 0 else -1))
    path["affine_corrections"] = [*corrections, end]
    path["attained_rate"] = witness_rate(path["nodes"])
    path["maximum_normalized_clock_offset"] = max(abs(x - y) for x, y in path["nodes"])


def analyze(parent, row, cuts, paired, ticks):
    low, high = tolerance_floors(row, paired)
    certified = test_tolerance(parent, row, cuts, low, ticks)
    result = {"lower_mm": low, "ordinal_upper_mm": high, "tolerance_test": certified}
    if certified["status"] != "reachable":
        return result | {"status": "unresolved"}
    chosen = clock_fit(ticks, boundaries(ticks, certified["edges"]))
    if "witness" in chosen:
        add_corrections(chosen, ticks, certified["edges"], paired)
    return result | {"status": "exact", "certified_upper_mm": low, "clock": chosen}
