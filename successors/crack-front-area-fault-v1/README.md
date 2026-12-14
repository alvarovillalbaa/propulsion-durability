# Projected area with one unidentified optical error

Use the [frozen projected-area fit](../crack-front-area-v1/README.md) and
the [single-fault peak framework](../crack-front-corrupt-v1/README.md).
Keep the union of every feasible area band from omitting one report.
[GFRP source data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

## Sharp width

Two feasible explanations share at least `n-2` reports. The original
honest-reading width on the shared positions bounds the gap between
their extreme areas. This gives the maximum of all two-omission
widths as an upper bound on the hull.

For a pair of omissions attaining the maximum, subtract the known
linear tilt. Use zero reports at all shared positions and put
`D(x) = distance(x, shared positions)`. Write the two trend functions
as `±(e + d/2 + k*D(x))`, with calibration allowance `e`, tube diameter
`d` and tilted slope bound `k`. Take each raw front as
`±(e + k*D(x) + d*min(1,D(x)/epsilon))`. The two fronts satisfy the tube
and the shared reports. At each disputed site use the raw value of
one of the two fronts. For epsilon below the site separation, the
same reports admit both fronts for every smaller epsilon. Their
area difference converges to the upper bound. Wide intervals can
therefore arise without knowing which observation is wrong.

## Minimum installed count

Three surviving readings achieve the intact width only at the
centers of equal bins, the unique optimum of the squared-gap sum.
With different possible omissions, that same surviving triple
cannot occur on every omission. This excludes four sites for one
known loss and five sites for one unidentified fault, as well as
smaller counts. For six sites, a weighted mean of the first-pair,
last-pair and middle-pair deletion penalties is a lower bound on
the maximum. The convex weighted sum has an exact unconstrained
stationary minimum of `37 W^2 / 200`, above the intact `W^2 / 6`.
The archived comparisons use the frozen area tube for each fold.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B study.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/crack-front-area-fault-findings.md) · [Verification](../../docs/results/2026/11-26/crack-front-area-fault-verification.json)
