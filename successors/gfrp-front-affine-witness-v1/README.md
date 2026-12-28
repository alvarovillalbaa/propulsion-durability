# An independent raw-offset witness for the two GFRP front shapes

The [calibrated shape study](../gfrp-front-shape-v1/README.md) keeps a
positive affine mismatch with a shared two-pixel shift in each photo.
Its independent two-pixel boxes leave the affine fit unresolved. Here
the same projective and interpolation model bounds the independent
radius from both sides.

Repeat the outer interval calculation at a three-quarter-pixel radius
for all 36 map pairs and both nominal-width pitch intervals. A positive
lower bound rules out an exact affine match throughout that radius.

For an actual feasible realization use midpoint pitches and keep every
projected transverse coordinate at its centre. Enumerate the map pairs
whose adjacent knots for the twenty off-centre probes are disjoint in
both frames. Select an affine line within the parent's rounded nominal
minimax bound. Split each probe's residual equally, with opposite signs,
between the two specimens. Apply its share to both neighboring knots.
Each centre knot receives its own correction so that re-anchoring leaves
a pure tilt on the entire probe grid. Invert the homographies to obtain
the required raw pixel locations and retain the smallest radius among
the eligible constructions.

The independent audit forward-projects the complete chosen raw offsets
and verifies every transverse coordinate and probe equality. The witness
is a realization within the assumed independent raw boxes. The two
archived frames, the polyline grid, the nominal width conversion and
the perturbation assumptions determine the interval. Its endpoints
measure geometric compatibility under those assumptions.
