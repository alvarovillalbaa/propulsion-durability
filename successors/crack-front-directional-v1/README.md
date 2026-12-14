# Directional slopes for sparse crack-front bounds

This AE-05 study reuses the three reserved-specimen folds and processed
GFRP fronts from the symmetric discrepancy study. It allows the trend to
rise and fall at different maximum rates across the observed 145 mm.
[Parent study](../crack-front-discrepancy-v1/README.md) · [Published fronts](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

## Width and placement

For positions (x<y), a trend's difference (g(y)-g(x)) lies
between (-m(y-x)) and (p(y-x)). At a given (p,m), the smallest
tube diameter (t=2r) admitting every donor is the maximum of zero,
the excess rise above (p(y-x)) and the excess fall above (m(y-x)).
These directed defects reach their maxima at the archived knots.
A directed cone envelope supplies a compatible trend if the
corresponding pairwise inequalities hold.

The maximum gap between the largest raw extension and the readings
depends on the upper cones. A gap of size (d) between probes costs
(h d), with (h=pm/(p+m)). The two end gaps cost (m d) and (p d).
With (n) readings over span (W), equalizing these costs attains
the smallest cover (Wh/n). Dividing (W) into equal bins puts each
probe at fraction (p/(p+m)) from its bin's left edge. The same rule
gives zero cover when one directional cap is zero. For equal readings
the sharp width is (t+Wh/n+2e) with axial tolerance (e). A flat
lower witness and upper cones give the two bounds, with a continuous
discrepancy approaching the upper value near a probe when necessary.

## Continuous fit

Each directed defect is the upper envelope of finitely many affine
pair constraints in its own slope. The fit traces its vertices by
intersecting supporting lines and querying the exact maximum excess.
Between adjacent certified vertices the supporting line is an
attained lower bound and the secant gives an equal upper bound.
Inverting the two frontiers gives the smallest (p,m) at each common
diameter. The harmonic expression is concave in nonnegative (p,m)
and nondecreasing in each. Between successive diameter knots, (p,m)
are affine in (t), so (t+Wh/n) is concave on each piece. It suffices
to compare all endpoints, including slope-zero cases. This certifies
the minimum over both continuous slopes and all fixed layouts.

The full-front check and the all-perturbation inclusion check use the
same two reserved repeats and the same higher-moment specimen as the
earlier comparison. Those checks quantify transfer in this archive.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/crack-front-directional-findings.md) · [Verification](../../docs/results/2026/11-25/crack-front-directional-verification.json)
