# A shared coupon energy coordinate across both GFRP demonstrators

Compare the three archived pre-edge intervals in the two 40 N·m
demonstrators over the nominal 50–100 mm strip. The earlier
[frame-offset comparison](../gfrp-axial-frame-drive-v1/README.md)
used DEM_04. This study admits the first DEM_03 interval as well.
[Experimental benchmark and source data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

An axial offset is uniform across each image. All five offsets are
measured against one absolute bound, and each adjusted front must stay
strictly before the nominal reinforcement edge. At a given energy (G),
the lower and upper coupon rates restrict each consecutive offset
difference. A path of images then gives affine bounds on the radius
between successive changes in which coupon sets each envelope.

Intersect the energy domain allowed by the intervals of both
specimens. Minimize the maximum of their radius bounds on each
piece of that domain, using the endpoints and pairwise intersections.
Check the open edge condition at the minimizing energies. For the
separate-energy comparison, take the greater of the two individual
infima, and check both specimens at that radius. Repeat all comparisons
with each coupon omitted, holding the full family's support fixed.
The independent audit intersects cycle inequalities for both specimens
in each ordered coupon-pair cell.

Use `python3 -B run_shared.py replay --freeze-sha256 SHA --study-sha256 SHA`
with the pins in the verification receipt. Run the independent
`audit_shared.py` with the same flags on the archived rows.

The fitted coordinate and offsets describe compatibility of these
processed images with the selected coupons. Actual registration,
local fracture driving force, and transfer to service loads require
separate evidence.
