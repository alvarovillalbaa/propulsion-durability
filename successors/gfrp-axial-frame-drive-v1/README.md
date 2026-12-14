# Frame offsets and a shared coupon drive in DEM_04

Carry forward the two pre-edge DEM_04 intervals and five-coupon
interpolant from the [strip-drive analysis](../gfrp-strip-drive-v1.0.1/README.md).
Each frame receives one uniform axial correction `x[i]` in mm. The
transverse coordinates and the original 50–100 mm strip stay fixed.
The middle correction enters both intervals with opposite signs.
[Carreras et al. dataset](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

At a fixed coupon energy `G`, let `l(G)` and `u(G)` be the envelope
rates. For each interval with raw observed range `[m, M]` and cycle
length `n`, its correction difference must lie in
`[n*(l(G)-m), n*(u(G)-M)]`. The corrected front stays strictly before
the reinforcement edge when `x[i] < c[i]`, where `c[i]` is the smallest
raw axial clearance of frame `i` over the strip.

For an offset bound `r`, every frame lies in `[-r, r]`. For any pair
of frames, sum the intervening difference bounds to get `[L, U]`.
The frame constraints require `r >= L/2` and `r >= -U/2`.
The closed edge guard also requires `r >= L-c[j]` and
`r >= -U-c[i]` for `i < j`. These bounds suffice on a path because
the least feasible offsets are the largest propagated lower bounds
from all three frames. Between successive changes of the coupon
envelope, each bound is affine in `G`. Their maximum is minimized
by checking interval endpoints and intersections. Check strict edge
attainment on the minimizing energy intervals. A closed-only witness
can be shifted downward by any positive amount to clear the edges,
while leaving both rate corrections unchanged.

The independent audit reads the original source values and checks
cycles of a difference-constraint graph. At each candidate radius,
cycle sums must be nonnegative, with strict positivity for cycles
that include any open bound. A second check making the radius open
rules out all smaller radii on the complete coupon support.

The result measures registration sensitivity in these processed
frames. It does not estimate the actual magnitude of registration
errors or a physical effect of the reinforcement.
