# Constructing one stationary DEM_02 distortion

The same spline is evaluated at the transverse image coordinate of
each of the five shifted frames. Per-frame affine axial terms stay
free. Removing the endpoint chord from each frame and its spline
values improves conditioning. Free affine endpoint terms recover
the removed contributions. A common affine term across all frames
can be fixed to zero because only their pair differences enter.

The spline is cubic between its original-image knots and has a
continuous second derivative. Its constant third derivative on
each interval is bounded by the trial cap. The positive-part cubic
basis integrates those constants three times. A shared quadratic
can be absorbed into the per-frame affine differences.

Each pair's corrected difference must fit the interval from
`-2e` to `(cycles[j]-cycles[i])*B + 2e`, where `e` is the reading
allowance and `B` the coupon rate width. As in the joint study,
these bounds give one consistent reading per frame and transverse
position, with the same reading used in both adjoining intervals.

The solver fits a single common excess on a finite sample. An
exact nonnegative dual certifies a lower excess for that sample
and spline template. Proposals are checked on the combined shifted
frame and spline breakpoints. Rational Bernstein bounds, with
subdivision where needed, give a sufficient continuous witness.
All rejected and unresolved attempts are retained.

Run `run_stationary_warp.py seal`, then `capture` with the printed
freeze digest. Pass the study digest too for `replay` and `audit`.
