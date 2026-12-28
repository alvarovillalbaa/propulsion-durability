# Transfer from 40 to 50 N·m in the GFRP benchmark

The [paper and public profiles](https://doi.org/10.1016/j.compositesb.2023.110529)
identify DEM_02 as the 50 N·m test and DEM_03 and DEM_04 as the
40 N·m controls over the early intervals used here. All eight
DEM_02 observations retain their geometrical screen. The first
four consecutive intervals have both nominal strip endpoints
before the reinforcement edge. Later intervals retain their
rates and edge status, outside the coupon comparisons.
[Archived data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

The study tests a constant coupon coordinate on the 50 N·m
chain and on each interval independently. A joint control links
both load groups by `G50 = (50/40)^2 G40` and compares only on
the supported intersection. The squared moment relation is
an unreinforced elastic proxy, not a measured local driving
force. The two archived 40 N·m fits and reported 310 J/m²
reference retain their support outcome without extrapolation.

For each donor set, axial radius and transverse geometry,
find the smallest symmetric widening `r` of the coupon rate
band `[L(E)-r,U(E)+r]`. Each interval with cycle span `n`
and observed extrema `a,b` constrains the endpoint offsets by
`n(L-a-r) <= x_next-x <= n(U-b+r)`.
Each frame lies in `[-R, min(R,edge_clearance)]` for the
closed problem. Consecutive path inequalities eliminate the
offsets. On each supported energy cell, the optimum is the
minimum of an upper envelope of affine lower bounds on `r`.
It occurs at a cell endpoint or a line intersection.
A difference-graph audit independently rules out every
smaller widening. Strict clearance attains the closed
optimum when its reported witness has all offsets below the
edge bound. Edge contact and geometry refusal remain explicit.

A width-only diagnostic gives the smallest widening necessary
under arbitrary axial corrections because they cannot narrow a
spatial rate range. The result compares archived plate fronts
and coupon specimens from one campaign. Physical fatigue law,
true registration, local energy release and transfer to rotating
parts remain separate.

```sh
python3.12 -B run_transfer.py replay --freeze-sha256 <freeze> --study-sha256 <study>
python3.12 -B audit_transfer.py --freeze-sha256 <freeze> --study-sha256 <study>
```
