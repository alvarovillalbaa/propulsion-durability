# Can a within-phase time change align the GFRP front histories?

Use the [previously audited paired-history study](../gfrp-front-affine-history-v1/README.md)
and the same 16 archived processed profiles and two transverse windows.
In each direction, match each observed source front to the counterpart's
continuous piecewise-linear interpolation between the four archived
checkpoints of the same load phase. The fit allows a separate axial
offset and transverse tilt at each matched time. Interpolation describes
the archived trajectory between observed endpoints for this diagnostic.
[Carreras et al.](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For source front `S`, target interval `[A,B]`, and time fraction `w`,
the residual at a transverse position `u` is `A(u)−S(u) + w(B(u)−A(u))
− intercept − tilt*u`. Its maximum absolute value over each transverse
interval occurs at one of the source or target knots, including the
window endpoints. The exact minimax linear program can start from a
subset of those constraints. Add the most violated positive and
negative residual constraints until the exact solution passes all
knots. Nonnegative dual weights certify a lower bound over the whole
target time interval. The optimum over the three certified intervals
is a lower bound even when the matched times must be ordered.

Check whether this bound is attained by increasing target times, at
least one cycle apart. First try the optimal independent time in each
interval. When those independent minima conflict, find the earliest
feasible time at the bottleneck bound, checkpoint by checkpoint.
The ordered witness can use different tilts at each source checkpoint.
It supplies a piecewise-monotone timing in each direction and phase.
The two fits have separate source schedules and can choose separate
time maps. The audit reconstructs the continuous geometry and all
primal and dual conditions with an independent Decimal CSV parser.
