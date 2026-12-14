# Transverse registration changes the GFRP coupon comparison

With all five coupons, the 40 N·m demonstrators retain a common
coupon energy coordinate of **227.5 J/m²** under either transverse
shift model at ±5 mm. The minimum uniform axial allowance per frame
is **1.821777 mm** with one common shift within each specimen and
**1.984952 mm** with independent shifts by frame. Both are attained
with strictly pre-edge fronts. The zero-shift allowance is
1.617812 mm. With independent ±5 mm shifts, every corrected front
keeps at least 0.669028 mm of nominal edge clearance.
[Experimental benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Transverse radius (mm) | Shared energy, common shift (axial mm) | Shared energy, independent shifts (axial mm) | Separate energies, independent shifts (axial mm) |
|---:|---:|---:|---:|
| 0 | 1.617812 | 1.617812 | 0.874310 |
| 0.5 | 1.617812 | 1.658602 | 0.915240 |
| 1 | 1.658602 | 1.699397 | 0.915240 |
| 2 | 1.699397 | 1.780987 | 0.956170 |
| 5 | 1.821777 | 1.984952 | 1.315925, infimum |
| 10 | 2.019812, infimum | 2.422500 | 2.019812, infimum |

Coupon omission matters most at the largest independent shift.
Removing F 17 raises the shared infimum from **3.004065 mm** at
±5 mm to **21.749274 mm** at ±10 mm and moves the selected energy
from 234.888 to 307.5 J/m². The widest observed rate range at
±10 mm spans 9.497 mm per 100,000 cycles. Without F 17 the
coupon bandwidth at the former 234.888 J/m² coordinate is only
7.140 mm per 100,000 cycles, so no uniform axial correction can
fit there. At the new infimum the final DEM_04 frame contacts the
edge. The difference graph excludes every smaller axial allowance
over all inherited energy cells. Separate energies at ±10 mm
require **2.493760 mm** and attain strict clearance in this
omission arm.

Each bound uses one fixed axial offset per frame and a fixed
energy coordinate for all admitted translations. Independent
shifts can move the earlier and later measurements to different
parts of the same nominal strip, widening the possible rate
spread. The largest rate and the smallest rate can use different
translations. Both must fit the coupon envelope. A common shift
only moves the strip on the same pair of profiles. Edge clearance
uses the entire translated strip in both models.

The first audit stopped on a solution whose axial allowance left
a translated frame beyond the edge. In the first capture, 36
solution cards had negative remaining clearance. The version 1.0.1
solver requires an axial allowance at least as large as the raw
overshoot of each individual frame. At ±10 mm, the unadjusted
last DEM_04 frame exceeds the edge by 2.019812 mm. That single
frame sets the separate-energy infimum with all coupons.
The corrected result retains the first capture and audit failure.
[First audit failure](../../../../successors/gfrp-transverse-robustness-v1/results/audit-failure.json) ·
[Versioned correction](../../../../successors/gfrp-transverse-robustness-v1.0.1/README.md)

The audit checks all six donor selections at each registered
transverse radius and both models, sharing the zero-shift case.
It reconstructs rate extrema from the literal profiles and
checks feasible offsets, global lower radius bounds and strict
edge clearance. The same five profiles and 27 coupon centers
underlie every comparison. Actual camera calibration, fracture
driving force and validation on rotating components remain open.
[Study](../../../../successors/gfrp-transverse-robustness-v1.0.1/README.md) ·
[Exact results](../../../../successors/gfrp-transverse-robustness-v1.0.1/results/study.json) ·
[Verification](gfrp-transverse-robustness-verification.json)
