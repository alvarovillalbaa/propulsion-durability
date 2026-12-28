# GFRP width mismatch after arbitrary linear axial registration

Use the pre-edge fronts and five-coupon width from the
[load-transfer study](../gfrp-load-transfer-v1/README.md).
For each adjacent pair take the difference between the two
piecewise-linear front profiles on the nominal 50–100 mm strip.
The minimum range after subtracting an affine function equals the
maximum vertical gap between the upper and lower hulls of that
piecewise-linear graph. At a positive maximum, one hull has an
observed point and the other has a chord. The gap is an exact
three-point contrast, invariant under offset and linear tilt. A
slope shared by the two hull supports attains the bound.

For independent transverse shifts up to ±5 mm, evaluate the same
contrast on each translated image over its whole shift interval.
It is piecewise affine in shift, with breakpoints where one
of the three coordinates crosses a source knot. The difference of
the two intervals gives a lower bound on the attainable contrast
magnitude for the whole shift rectangle. A new witness from the
rectangle midpoint can improve the lower bound. Subdivide if needed
and preserve leaves up to the declared depth limit.

Divide a front difference by its recorded elapsed cycles. A symmetric
enlargement of the coupon rate band requires at least half of the
positive excess of the certified width over the largest supported
coupon width. This test allows every interval independent translations
and tilts, even if they would place a corrected frame beyond the edge.
The reported widths concern the published planar projections.

Run `python3.12 -B study.py seal`, then
`capture --freeze-sha256 PIN` once. Reproduce with
`replay --freeze-sha256 PIN --study-sha256 HASH` and check the
certificates with `audit.py --freeze-sha256 PIN --study-sha256 HASH`.
[Source profiles](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
