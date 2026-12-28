# Crack advance across the width of the GFRP demonstrators

The [coupon comparison](../gfrp-coupon-demonstrator-v1/README.md)
used the plate center at 75 mm. This successor keeps the same
eight 40 N·m profiles and the same admissible constant-drive
comparisons. It asks whether the center represents the slowing
front and how the answer changes across the plate.
[Carreras et al. and design geometry](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Benchmark data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

Intersect the observed transverse support of the four profiles
per demonstrator with the nominal plate. Divide that common
support at the nominal 50 and 100 mm sides of the reinforcement
strip. Retain both outer regions and the strip on the same
coordinates at every checkpoint. Use piecewise-linear axial
extension as recorded. For each of the six neighboring cycle
intervals, report the exact extrema and width-weighted mean of
signed growth in each region and across the common span.

Only for the three intervals admitted by the parent geometry
screen, classify transverse width inside the strip as below,
inside or above the inherited growth range around 310 J/m².
These widths are calculated at the actual piecewise-linear
crossings and rounded outward to 10⁻⁹ mm. The classification
uses the nominal edge and recorded endpoints. It leaves the
local drive and the time of crossing the edge unresolved.

Compare successive interval rates at each transverse coordinate.
For an initially positive minimum slowdown, give the smallest
symmetric axial offset per image that can erase strict slowing
at any point. Each image may move uniformly in the axial direction.
The middle image is shared by the two rates. If their cycle counts
are `m` and `n`, the maximum change in the rate contrast is
`2 * (1/m + 1/n)` times the offset allowance. Report zero if the
nominal rate contrast already fails to be positive everywhere.
This is a deterministic sensitivity with no fitted error radius.

The width-weighted mean growth contrast between the reinforced
strip and the two outer regions cancels any common axial offset
of each image. It describes relative front shape evolution.
Transverse registration and nonuniform axial distortions remain
outside that cancellation. Signed increments are preserved.
No physical reversal, mechanism or independent-lot effect
follows from a local signed secant in the archived front.
