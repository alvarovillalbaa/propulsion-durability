# GFRP front comparison with uncertainty in transverse origin and scale

The [previous comparison](../gfrp-front-transverse-stability-v1/README.md)
allowed independent, time-stable origin shifts. The [protocol](protocol.json)
keeps those ±5 mm shifts and adds an independent scale error for each specimen.
The map from nominal ordinate `y` to archived ordinate is
`y + shift + scale_error * (y - 75 mm)`. The shift and scale remain fixed
across both load phases. All evaluated coordinates lie on archived profiles.

The phase-transition subtraction cancels a stationary axial profile. For
three nominal points, subtracting the endpoint chord cancels the affine
terms. A mismatch in that chord residual bounds the maximum transition
error from below. Half of the transition bound applies to the matched
history, and half of the history bound is the necessary error halfwidth
for each processed frame.

Extend each inherited shift rectangle over both independent scale
intervals. A piecewise linear archived profile changes its slope only
when a transformed ordinate crosses a knot. For each specimen and chord,
these conditions form straight lines in origin-shift and scale space.
Enumerating their intersections with one another and the box boundary
gives exact chord extrema over the continuous cell. These extrema extend
the inherited lower certificates. A separate raw-profile audit follows
each boundary and knot line in the opposite coordinate and verifies the
same bounds.

The upper witnesses from the shift-only study remain admissible at
zero scale error. This gives bounds for the enlarged model. The dilution
in the lower certificate is a sensitivity to the specified calibration
allowances. Those allowances require independent metrology to apply
them to the actual experimental apparatus.

[Findings](../../docs/results/2026/12-04/gfrp-front-transverse-scale-findings.md) ·
[Verification](../../docs/results/2026/12-04/gfrp-front-transverse-scale-verification.json)
