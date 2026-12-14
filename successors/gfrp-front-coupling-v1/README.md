# One continuous clock correspondence for the archived GFRP fronts

Use the 16 archived processed profiles and two transverse windows
from the [directional retiming study](../gfrp-front-retiming-v1/README.md).
Interpolate each specimen between consecutive checkpoints of the same
load phase. Normalize the cycles in each phase from zero at its first
observation to one at its last. A single pairing traverses both histories
continuously and in order, from the first pair to the last. Its distance
is the worst axial residual over the entire pairing and transverse
window after a time-varying axial offset and transverse tilt.
[Carreras et al.](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

The matched phase endpoints and the earlier directional optima give
a necessary residual bound. Test it on the grid of observed phase
intervals. Each cell has a convex feasible region because its axial
residual at each transverse knot is affine in the two times and the
two registration parameters. On an internal edge, one front is
observed and the other interpolated. The previously certified edge
minimum identifies empty edges. Two exact time optimizations certify
both limits of each remaining feasible interval. An in-cell path can
be replaced with a straight segment by convexity. Enumerate the order
of the four internal crossings and propagate feasible intervals.
[Alt and Godau](https://webspace.science.uu.nl/~kreve101/asci/ag-cfdbt-95.pdf)

At the minimum residual, test the smallest reciprocal rate factor
`r ≥ 1` for which the shared map's local slope lies in `[1/r,r]`.
Globally, a match `(x,y)` is possible only if it can connect to both
endpoints at the prescribed rate. The four ratios
`y/x`, `x/y`, `(1−y)/(1−x)` and `(1−x)/(1−y)` lower-bound the
factor. Their maximum decreases toward `y=x` from either side. Each
mandatory crossing therefore gives a bound by choosing the feasible
coordinate nearest to its fixed coordinate. Take the largest bound and
test whether a full path attains it. Interpolate the affine corrections
between successive crossings in the same grid cell.

The independent audit reconstructs the spatial knots, checks all
reused minimum-error and new edge-extremum certificates, and projects
the clocks by eliminating the incoming variable from the joint linear
inequalities. The clock describes alignment of the interpolated
profiles. Physical timing and transfer to calibrated image errors
remain separate measurements.
