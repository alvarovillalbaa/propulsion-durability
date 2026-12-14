# Minimum translation with one static quadratic correction

This study keeps the same GFRP profiles, time-order model, 50–100 mm strip,
and static tilt and bow. It restricts the threshold question to the range
from zero to ±25 µm of per-image axial translation. The bow domain is
±4 mm at either edge.

The zero-translation proof stores two crossed bounds on the signed edge
bow for each orientation of the extra higher-load pair. Each source row
acquires a term `−2e` when the per-image translation halfwidth is `e`.
The fixed bow-domain rows retain their constants. Lift the two crossed
bounds to affine functions of `e` and solve for their intersection in
each orientation. At least one of the opposing bounds is strict.
The lower of the two intersections therefore gives an open necessary
translation threshold. The predecessor excludes tied pair times and
rules out alternative directions for the two decisive pairs throughout
this translation range.

At the smaller intersection, solve for the boundary tilt using the
binding source rows. Evaluate continuous adjacent-frame comparisons
and chain sums under the predecessor's shared clock. Feasibility in
closure at that point identifies the exact threshold because strictly
feasible registrations approach it from the previous 25 µm witness.
If the boundary bow is also on the existing affine frontier and its
source inequalities persist, convexity extends that frontier down to
the new threshold. The endpoint remains open. If the boundary fails
the continuous comparisons, keep the resulting lower and upper bounds.

An independent audit reads the raw profiles with the alternate decoder,
recomputes the affine intersections, and checks the continuous comparison
certificate. The study describes geometric compatibility of the observed
profiles under this correction family. It carries no metrology estimate
or prospective growth prediction.
