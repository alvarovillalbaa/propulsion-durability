# Construct a full-strip correction with a smaller temporal drift rate

The [drift bounds](../gfrp-optical-drift-v1/README.md) leave a gap between
the four-point exclusions and the full-strip witness inherited from
independently smoothed images. Retain the five frames, coupon width
and reading tolerance. Set the stationary component to zero. Seek
one piecewise-cubic change between each adjacent pair of frames on
the registered 50–100 mm strip.

The frame correction is the sum of all earlier changes. This enforces
one correction per frame across all ten pair constraints. Each change
has an arbitrary initial quadratic and piecewise-constant third
derivatives, with a continuous second derivative at the knots.
The maximum derivative magnitude divided by elapsed cycles bounds
temporal drift. Summation bounds every nonadjacent pair as well.

Use the archived full-strip alignment and the rounded passing
alignment from the necessary drift test. A floating linear solver
proposes corrections and a common drift rate at registered sample
points. Round coefficients to rationals. A separate exact cubic
check enforces the original pair residual bands on the union of
image and spline knots, including between observations. Refine the
finite proposal grid at intervals that straddle a required bound
when necessary. Keep all failed proposals and certify the sufficient
rate only for checked full-strip witnesses.

The search covers two fixed alignments and one spline grid. An
unsuccessful proposal leaves other alignments and correction functions
open. The archived drift bound and the previously sufficient witness
remain available. No camera calibration or material transfer is inferred.
