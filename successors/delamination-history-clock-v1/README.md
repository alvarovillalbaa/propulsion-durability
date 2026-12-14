# Transfer a delamination memory horizon between loading schedules

Figure 14a in Jensen et al. plots cumulative crack extension
restricted to high-load cycles. It contains two series with
100-cycle high blocks and one with 200-cycle high blocks. The
study compares two ways to transfer a fitted transient between
them. Both use the same fitted curve on the donor schedule.
[Source paper](https://doi.org/10.1016/j.compositesb.2021.109296) ·
[Protocol](protocol.json) · [Prior within-block check](../repeated-upstep-v1/README.md)

The transient rate decays linearly to zero over an authored
horizon. One transfer keeps that horizon in high-cycle units.
The other preserves the nominal number of high-block equivalents,
so doubling the target block length doubles the horizon. Donor
selection uses only the increments on the shared 100-cycle grid.
Two same-schedule controls use each 100-cycle series in turn as
the donor.

The extraction encloses the coloured vector paint at each query.
Midpoints are used for fit and point scores. The report also bounds
the error contrast over the target reading intervals for fixed donor
fits. An independent audit checks nonnegative fit optimality,
candidate selection and each forecast.

```sh
python3.12 -B study.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
