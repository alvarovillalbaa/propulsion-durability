# Comparing two GFRP fronts on a calibrated transverse axis

Use the two late annotated photos, their raw correspondence centres, and
the six late-frame projective checker maps per specimen from the
[pinned front projection](../../docs/results/2026/12-03/gfrp-front-projection-findings.md).
For each map, anchor both axes at the inherited 75 mm row and express
them in the conditional nominal-width scale. The positive axial axis
is the checker map's axial coordinate. Interpolate the polyline on a
common transverse grid from −20 to +20 mm. The alignment compares local
front shapes at the two archived cycles. Their acquisition times and
absolute axial positions are separate quantities.

For the uncertainty cases, enclose the possible calibrated coordinates
of every vertex. Independent raw boxes use corner evaluations and
independent anchor subtraction. For one shared raw offset, evaluate
each point minus the anchor in the same offset, using the rational
common-coordinate enclosure. Bound the intersection of each possible
adjacent segment with the transverse probe. Keep the pitch constant
within any realization and propagate its interval in both axes.

Compare DEM_04 minus DEM_03 at the same calibrated transverse points.
Opposite edge signs imply a crossing after the common point alignment.
An independent constant translation allowance per front must absorb
at least half the smaller of those opposing edge margins to permit one
ordering. For the affine comparison, every three-point contrast has
zero constant and linear moments. Its absolute value divided by two
bounds the residual after an arbitrary relative translation and tilt.
On a finite grid the maximum of these contrasts equals the minimax
affine distance. Within box enclosures a zero lower bound leaves the
existence of an actual registering transform unresolved.

The audit generates its own interpolation bounds. It uses projective
derivative intervals for the common-offset case, and validates affine
certificates through three-point witnesses and slope feasibility. The
registered perturbations are geometric sensitivity models. The archive
does not supply a measured front-error distribution.
[Carreras et al.](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
