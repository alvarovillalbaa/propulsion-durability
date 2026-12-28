# Axial and transverse registration of GFRP slowdown

Keep the eight processed 40 N·m profiles from the
[spatial growth study](../gfrp-spatial-growth-v1/README.md).
For each of the four successive-rate comparisons, test how much
modeled registration error can erase the decline in advance rate
somewhere across the common measured width.
[Carreras et al. benchmark profiles](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

At transverse coordinate y, each of the three frames may use y
plus an independent fixed transverse shift of at most r mm.
Each selected coordinate must be inside that frame's measured
support. Close to an edge, this requirement clips the shift window.
The target domain is fixed to the parent's common support for all r.
Each frame may also have an independent fixed uniform axial offset
of at most a mm. The middle frame participates in both rates.

The earlier-minus-later rate is a weighted sum of the three axial
extensions. Minimize each weighted extension independently over
its transverse window. Between successive shifted profile knots,
the minimum is the lower envelope of at most three affine
functions: the two moving or clipped endpoints and the least
interior knot. The sum is concave on each such cell, so a global
minimum occurs at an endpoint of a cell. Retain an attaining
coordinate and the three source coordinates at each minimum.

An axial offset can further lower the minimum by a times the
sum of the absolute weights. Dividing a positive transverse-only
minimum by that sum gives the smallest axial allowance that can
erase strict slowing. Report this for the common span and nominal
50 mm strip at the registered radii. For the common span, bound
the first transverse-only loss of strict slowing by bisection
to a bracket no more than 0.001 mm wide. Report beyond-range
results when strict slowdown survives through 10 mm.

The audit uses literal CSV rows, barycentric interpolation and
independent enumeration of each window's interior knots. Sharpness
is conditional on these processed profiles, piecewise-linear
interpolation and the registration model. The study reuses the
same two sections of the benchmark. It does not measure camera
error, a material fatigue law or remaining component life.
