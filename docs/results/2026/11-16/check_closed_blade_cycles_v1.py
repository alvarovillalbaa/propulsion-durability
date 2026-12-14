"""Independent closed-rainflow software verification; not a fatigue experiment.

The reference below uses exact Fraction values, cyclic monotone-point removal
and global-minimum adjacent-pair elimination. It does not use the subject's
maximum-peak anchor, reversal extractor, stack, or comparison/reduction helpers.
Six small fixtures are independently authored here; no NASA/ASTM example/table
is reproduced. NASA-CR-181941 is the method reference used in the review, not
an empirical blade dataset or a material-life model.

Every ring of length1..7 over {-1,0,1} is checked under six transformations:
original, cyclic rotation, traversal reversal, +7 stress offset, sign reversal,
and twofold block repetition. This gives19,674 algorithm evaluations. Exact
range/mean histograms, full-cycle counts, half-range and total variation are
checked. Two unsupported subnormal probes must explicitly refuse, not filter.

The source under review is executed only to obtain its rainflow_closed callable;
the independent reference does not import that algorithm or its helpers. The
consumer root defaults to four parents above this file; --consumer-root can
point elsewhere. An externally supplied expected source SHA is mandatory, so
the same review cannot silently attach itself to changed scientific code.

Example, from any working directory (replace HASH with the reviewed source SHA):
  PYTHONDONTWRITEBYTECODE=1 python3.12 /path/to/this_script.py \
      --expected-consumer-sha256 HASH

This script writes no files and captures no new experimental outcomes. Counts
are deterministic software checks, not measurements, fatigue damage, life,
maintenance authority or a preregistration claim.
"""

import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys
from types import ModuleType


VERSION = "closed-blade-cycle-arithmetic-review/1.0.0"
VERIFIER_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def reference(closed):
    """Different exact cyclic four-point reduction, with no extreme anchor."""
    values = []
    for raw in closed[:-1]:
        value = F(raw)
        if not values or values[-1] != value:
            values.append(value)
    while len(values) > 1 and values[0] == values[-1]:
        values.pop()
    # Remove one strictly intermediate cyclic point at a time. Equal adjacent
    # values were already removed; the surviving ring alternates maxima/minima.
    while len(values) > 2:
        for index, value in enumerate(values):
            previous, following = values[index - 1], values[(index + 1) % len(values)]
            if previous < value < following or following < value < previous:
                del values[index]
                break
        else:
            break
    histogram = Counter()
    if len(values) < 2:
        return histogram
    while len(values) > 2:
        size = len(values)
        index = min(range(size), key=lambda i: abs(values[(i + 1) % size] - values[i]))
        left, right = values[index], values[(index + 1) % size]
        # The global minimum adjacent range is no larger than either outside
        # neighbor: it is an admissible cyclic four-point pair. Removing this
        # loop deletes exactly twice its range from the total variation.
        pair_range = abs(left - right)
        assert pair_range > 0
        histogram[pair_range, (left + right) / 2] += 1
        values = values[1:-1] if index == size - 1 else values[:index] + values[index + 2:]
    if len(values) == 2:
        histogram[abs(values[0] - values[1]), sum(values) / 2] += 1
    return histogram


def subject_histogram(counter, closed):
    result = counter(closed)
    histogram = Counter()
    for cycle in result["cycles"]:
        assert type(cycle["count"]) is int and cycle["count"] > 0
        pair_range, mean = F(cycle["range_Pa"]), F(cycle["mean_stress_Pa"])
        assert pair_range > 0 and 2 * F(cycle["amplitude_Pa"]) == pair_range
        histogram[pair_range, mean] += cycle["count"]
    assert result["half_cycle_count"] == 0
    assert sum(histogram.values()) == result["full_cycle_count"]
    assert len(result["cyclic_reversal_indices"]) == 2 * result["full_cycle_count"]
    variation = sum(abs(F(right) - F(left)) for left, right in zip(closed, closed[1:]))
    assert 2 * sum(pair_range * count for (pair_range, mean), count in histogram.items()) == variation
    assert F(result["total_variation_Pa"]) == F(result["twice_counted_range_sum_Pa"]) == variation
    assert result["filtering_or_binning"] == "none"
    return histogram


def fixtures():
    return [
        ("phase_seam_is_not_a_reversal", [0, 10, 0, -10, 0], Counter({(F(20), F(0)): 1})),
        ("nested_excursion", [0, 10, 4, 8, 0], Counter({(F(4), F(6)): 1, (F(10), F(5)): 1})),
        ("plateaus_and_seam", [0, 0, 4, 4, 1, 1, 3, 3, 0, 0], Counter({(F(2), F(2)): 1, (F(4), F(2)): 1})),
        ("equal_range_ties", [0, 4, 1, 5, 2, 6, 0], Counter({(F(3), F("2.5")): 1, (F(3), F("3.5")): 1, (F(6), F(3)): 1})),
        ("repeated_global_maximum", [10, 14, 10, 14, 10], Counter({(F(4), F(12)): 2})),
        ("constant", [7, 7, 7], Counter()),
    ]


def verify(root, expected_source_sha256):
    if not __debug__:
        raise RuntimeError("verification assertions require execution without -O")
    path = root / "successors/closed-blade-cycles-v1/closed_blade_cycles.py"
    source = path.read_bytes()
    observed_hash = hashlib.sha256(source).hexdigest()
    assert observed_hash == expected_source_sha256, "reviewed consumer source bytes changed"
    # No import cache/pyc file and no import of the producer or legacy AE05 model.
    sys.dont_write_bytecode = True
    module = ModuleType("_independently_reviewed_closed_rainflow_subject")
    module.__file__ = str(path)
    exec(compile(source, str(path), "exec"), module.__dict__)
    assert module.VERSION == "closed-blade-cycle-exposure/1.0.0"
    counter = module.rainflow_closed

    for name, closed, expected in fixtures():
        assert reference(closed) == subject_histogram(counter, closed) == expected, name
    checked = 0
    for length in range(1, 8):
        for values in itertools.product((-1, 0, 1), repeat=length):
            ring = list(values)
            closed = ring + [ring[0]]
            expected = reference(closed)
            assert subject_histogram(counter, closed) == expected, ("original", closed)
            rotated = ring[1:] + ring[:1]
            assert subject_histogram(counter, rotated + [rotated[0]]) == expected, ("phase", closed)
            assert subject_histogram(counter, list(reversed(closed))) == expected, ("reverse", closed)
            shifted = Counter({(pair_range, mean + 7): count for (pair_range, mean), count in expected.items()})
            assert subject_histogram(counter, [value + 7 for value in closed]) == shifted, ("offset", closed)
            signed = Counter({(pair_range, -mean): count for (pair_range, mean), count in expected.items()})
            assert subject_histogram(counter, [-value for value in closed]) == signed, ("sign", closed)
            repeated = Counter({pair: 2 * count for pair, count in expected.items()})
            assert subject_histogram(counter, ring * 2 + [ring[0]]) == repeated, ("repeat", closed)
            checked += 6
    assert checked == 19674

    underflow_refusals = []
    for name, closed in (("positive_subnormal_range", [0., 5e-324, 0.]),
                         ("subnormal_nonzero_mean", [-5e-324, 1e-323, -5e-324])):
        try:
            counter(closed)
        except ValueError as exc:
            underflow_refusals.append({"case": name, "reason": str(exc)})
        else:
            raise AssertionError((name, "unsupported cycle accepted instead of numeric-domain refusal"))
    assert len(underflow_refusals) == 2
    assert hashlib.sha256(path.read_bytes()).hexdigest() == observed_hash, "consumer changed during verification"
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == VERIFIER_SHA256, "verifier changed during execution"
    return {"status": "PASS", "verifier_version": VERSION,
            "evidence_stage": "independent software arithmetic review; not an experiment or preregistration",
            "consumer_schema_version": module.VERSION, "consumer_source_sha256": observed_hash,
            "verifier_source_sha256": VERIFIER_SHA256, "independently_authored_oracles": 6,
            "distinct_exhaustive_rings": 3279, "exhaustive_and_symmetry_evaluations": checked,
            "symmetries": ["cyclic phase rotation", "traversal reversal", "+7 mean-stress offset", "sign reversal", "twofold block repetition"],
            "exact_checks": ["range/mean histogram", "full-cycle count", "zero half cycles", "amplitude=range/2", "closed total variation=2*sum(count*range)"],
            "explicit_underflow_refusals": underflow_refusals, "NASA_ASTM_example_reproduced": False,
            "new_measurements": 0, "fatigue_curve_or_life_claim": False, "writes": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--consumer-root", type=Path, default=Path(__file__).resolve().parents[4])
    parser.add_argument("--expected-consumer-sha256", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{64}", args.expected_consumer_sha256):
        parser.error("--expected-consumer-sha256 must be the reviewed lowercase SHA256")
    print(json.dumps(verify(args.consumer_root.resolve(strict=True), args.expected_consumer_sha256), sort_keys=True))


if __name__ == "__main__":
    main()
