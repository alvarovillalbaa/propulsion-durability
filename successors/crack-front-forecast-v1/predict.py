"""Build linear profile forecasts from target history and archived donor increments."""

from fractions import Fraction as Q
from typing import NamedTuple


class Profile(NamedTuple):
    cycle: int
    curve: object
    width_mean: Q


class Forecast(NamedTuple):
    offset: Q
    terms: tuple

    def width_mean(self):
        return self.offset + sum(weight * row.width_mean for row, weight in self.terms)


def require(condition, label):
    if not condition:
        raise ValueError(label)


def predictions(history, query_cycle, donor, phase_count):
    require(history, "an observed target profile is required")
    i = len(history) - 1
    current = history[-1]
    require(query_cycle > current.cycle and len(donor) > i + 1, "supported forecast request")
    first, next_donor = donor[i], donor[i + 1]
    donor_mean = next_donor.width_mean - first.width_mean
    require(donor_mean > 0, "positive archived width-mean advance")
    switch = i == phase_count - 1
    phase_start = 0 if i < phase_count else phase_count
    calibrated = not switch and i > phase_start
    factor = Q(1)
    if calibrated:
        old_donor_mean = first.width_mean - donor[phase_start].width_mean
        require(old_donor_mean > 0, "donor prior phase progress")
        factor = (current.width_mean - history[phase_start].width_mean) / old_donor_mean
        require(factor > 0, "target prior phase progress")
    persistence = ((current, Q(1)),)
    results = {
        "persistence": Forecast(Q(0), persistence),
        "donor_uniform": Forecast(donor_mean, persistence),
        "donor_spatial": Forecast(Q(0), (*persistence, (first, Q(-1)), (next_donor, Q(1)))),
        "phase_uniform": Forecast(factor * donor_mean, persistence),
        "phase_spatial": Forecast(Q(0), (*persistence, (first, -factor), (next_donor, factor))),
    }
    if i:
        prior = history[-2]
        require(current.cycle > prior.cycle, "nonzero target history interval")
        ratio = Q(query_cycle - current.cycle, current.cycle - prior.cycle)
        results["target_secant"] = Forecast(Q(0), ((current, 1 + ratio), (prior, -ratio)))
    for raw, spatial in (("donor_uniform", "donor_spatial"), ("phase_uniform", "phase_spatial")):
        require(results[raw].width_mean() == results[spatial].width_mean(), "matched predicted advance")
    phase = "transition" if switch else "lower_load" if i < phase_count else "higher_load"
    return results, {"phase": phase, "phase_multiplier": factor, "phase_multiplier_learned": calibrated}
