# Affine shape agreement across both GFRP fatigue phases

Use the 16 archived processed profiles of the two repeats. Pair them by
checkpoint ordinal within the 40 and 60 Nm load phases. Separately track
consecutive changes within each specimen and the pair with native
calibration already available. Fit two nested windows of the exported
transverse axis. The low-load native images were listed by the publisher
and could not be obtained in this session. The coordinates here retain
the publisher's image processing. [Carreras et al., Appendix B](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For each pair let `D(u)` be the axial difference of the two continuous
piecewise-linear fronts at `u = y−75 mm`. A trial tilt `s` gives an
optimal halfwidth of half the range of `D(u)−s*u`, with a separate
vertical offset per pair. All extrema of this continuous piecewise-linear
function occur on the union of the measured knot grids and the window
ends. The attainable width is a convex piecewise-linear function of
`s`. Adjacent edges of the upper and lower hulls give its breakpoints.
Within each slope interval the width is an affine function formed by two
observed knot values. Their upper envelope over any checkpoint group
gives its exact best shared slope and residual.

The independent audit reconstructs all continuous differences with a
Decimal-based parser. For each fitted slope it checks all knot residuals
and uses two active knot-comparison lines with opposite slope signs as
a global certificate. Each pair uses its own offset, given by the
midpoint of its residual range. The static tilt comparison asks whether
the paired shapes agree pointwise within a stated axial allowance. Growth
order and specimen clock alignment remain separate questions.
