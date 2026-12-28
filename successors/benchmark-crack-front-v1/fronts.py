"""Admit the frozen source and compute piecewise-linear crack-front geometry."""

from bisect import bisect_left
import csv
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
HEADER = ["Crack Extension [mm]", "Y-coordinate [mm]"]
FILENAME = re.compile(r"CrackExtension_Cycle(\d+)\.txt")
NUMERIC = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")


class Curve(NamedTuple):
    positions: tuple
    extension: tuple

    def at(self, where):
        i = bisect_left(self.positions, where)
        require(0 <= i < len(self.positions) and self.positions[0] <= where, "observed domain only")
        if self.positions[i] == where:
            return self.extension[i]
        t = (where - self.positions[i - 1]) / (self.positions[i] - self.positions[i - 1])
        return self.extension[i - 1] + t * (self.extension[i] - self.extension[i - 1])


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    path = HERE / "source/acquisition.json"
    require(digest(path) == plan["acquisition_sha256"], "pin versioned transport")
    receipt = load(path)
    require(receipt["status"] == "PASS" and receipt["doi"] == plan["dataset_doi"]
            and receipt["licence"] == "CC BY 4.0", "DOI and CC BY 4.0")
    for name, expected in receipt["metadata_sha256"].items():
        require(digest(HERE / name) == expected, f"unchanged catalogue {name}")
    meta = load(HERE / "source/snapshot.json")
    require(meta["doi"] == receipt["doi"] and meta["version"] == 2
            and meta["licence"]["short_name"] == receipt["licence"], "catalogue version and reuse rights")
    slots = {name: {} for name in plan["specimens"]}
    folders = load(HERE / "source/folders.json")
    appendix, = [node["id"] for node in folders if node["name"] == "Appendix B"]
    csv_folder, = [node["id"] for node in folders if node["name"] == "CSV files" and node["parent_id"] == appendix]
    all_bytes = 0
    for name in slots:
        folder, = [node["id"] for node in folders if node["name"] == name and node.get("parent_id") == csv_folder]
        available = load(HERE / f"source/{name.lower().replace('_', '')}.json")
        bodies = {entry["file_id"]: entry for entry in receipt["files"] if entry["path"].startswith(f"source/{name}/")}
        require(len(bodies) == len(available) == plan["expected_snapshots_per_specimen"], "complete snapshot roster")
        for entry in available:
            require(entry["folder_id"] == folder, "same Appendix B CSV specimen")
            body = bodies[entry["id"]]
            name_match = FILENAME.fullmatch(entry["filename"])
            require(name_match is not None and body["path"] == f"source/{name}/{entry['filename']}",
                    "exact cycle and specimen identity")
            cycle = int(name_match[1])
            candidate = HERE / body["path"]
            identity = entry["content_details"]
            require(cycle not in slots[name] and body["http_code"] == 200
                    and candidate.stat().st_size == body["bytes"] == identity["size"]
                    and digest(candidate) == body["sha256"] == identity["sha256_hash"]
                    and body["url"] == identity["download_url"], "unchanged publisher front")
            slots[name][cycle] = candidate
            all_bytes += body["bytes"]
    require(sum(len(x) for x in slots.values()) == len(receipt["files"])
            and all_bytes == receipt["body_bytes"], "all source bytes and bodies")
    return slots


def read(path, header):
    with path.open(newline="", encoding="ascii") as handle:
        rows = csv.reader(handle)
        if header:
            require(next(rows) == HEADER, "declared coordinate header")
        pairs = []
        for row in rows:
            require(len(row) == 2 and all(NUMERIC.fullmatch(cell) for cell in row), "whole numeric coordinate row")
            extension, position = map(Q, row)
            pairs.append((position, extension))
    y, x = zip(*pairs, strict=True)
    require(len(y) > 1 and all(b > a for a, b in zip(y, y[1:])), "strictly increasing transverse coordinate")
    return Curve(y, x)


def crop(curve, left, right):
    require(curve.positions[0] <= left < right <= curve.positions[-1], "entire registered transverse span observed")
    track = [left, *(y for y in curve.positions if left < y < right), right]
    return Curve(tuple(track), tuple(curve.at(y) for y in track))


def geometry(curve, probes):
    length = curve.positions[-1] - curve.positions[0]
    integral = sum((y1 - y0) * (a0 + a1) / 2
                   for y0, y1, a0, a1 in zip(curve.positions, curve.positions[1:],
                                             curve.extension, curve.extension[1:]))
    mean = integral / length
    low, high = min(curve.extension), max(curve.extension)
    values = [curve.at(curve.positions[0] + p * length) for p in probes]
    return {
        "width_mean_mm": mean, "minimum_mm": low, "leading_mm": high, "probe_extensions_mm": values,
        "leading_minus_mean_mm": high - mean, "leading_minus_center_mm": high - values[1],
        "leading_minus_sparse_max_mm": high - max(values),
        "best_scalar_mm": (high + low) / 2, "unavoidable_scalar_max_error_mm": (high - low) / 2,
    }


def errors(grid, ordinates, scale, area):
    lower = upper = 0
    for y0, y1, a, b in zip(grid, grid[1:], ordinates, ordinates[1:]):
        amount = area(a, b, y1 - y0)
        ticks, residue = divmod(amount.numerator * scale, amount.denominator)
        lower += ticks
        upper += ticks + bool(residue)
    span = grid[-1] - grid[0]
    return {"width_MAE_mm": [Q(lower, scale) / span, Q(upper, scale) / span],
            "maximum_error_mm": max(map(abs, ordinates))}


def absolute_area(a, b, width):
    if a * b >= 0:
        return (abs(a) + abs(b)) * width / 2
    return (a**2 + b**2) * width / (2 * (abs(a) + abs(b)))


def compare(previous, target, center, scale):
    grid = sorted(set(previous.positions) | set(target.positions))
    t_center = target.at(center)
    shift = t_center - previous.at(center)
    flat, shifted = [], []
    for y in grid:
        now = target.at(y)
        flat.append(t_center - now)
        shifted.append(previous.at(y) + shift - now)
    return {"center_mm": t_center, "alignment_shift_mm": shift, "breakpoints": len(grid),
            "flat": errors(grid, flat, scale, absolute_area),
            "shifted": errors(grid, shifted, scale, absolute_area)}
