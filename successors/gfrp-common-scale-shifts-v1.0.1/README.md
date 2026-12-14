# Common axial magnification with independent transverse translations

Version 1.0.1 reads the legacy shift coordinates from their
structured array. The [first capture failed before a numerical
outcome](../gfrp-common-scale-shifts-v1/results/failure.json) when a
slash served as both a coordinate separator and a fraction marker.
The experimental design and budgets remain the same.

The [earlier study](../gfrp-shifted-scale-v1/README.md) allowed
independent axial scale factors for the first DEM_02 interval.
Here both images, or all five images in the joint comparison,
share one factor. Each image still has its own transverse
translation, axial tilt, offset and bounded reading correction.
[Published GFRP measurements](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For two fixed translations, write D for the late minus early
front. Let W be the minimum width of a strip bounded by two
parallel affine functions containing D. The admissible growth
band and both reading allowances give a total permitted width B.
A common scale s is feasible exactly when s W ≤ B. The minimum
deviation from unit scale is therefore max(0, 1−B/W), with zero
deviation for W=0.

The vertical gap between the upper concave and lower convex
hulls of D is piecewise affine. Its maximum equals W. At a
positive maximum the upper and lower hulls have a common
supporting slope. The attaining slope and the three-point
contrast at that ordinate certify both inequalities. The
contrast's weights sum to zero, cancel the first moment, and
put unit positive and unit negative mass on the two sides.

A fixed contrast remains a lower bound for W in a translation
rectangle. Each frame contribution is affine between its
translated source knots, so its exact minimum occurs at a knot
or endpoint. Another certificate moves all three ordinates
together to keep their locations fixed in one of the source
frames. The other contribution depends only on the relative
translation. Use this certificate where all moving ordinates
stay inside the registered strip. These lower bounds and an
attaining center give the global radius enclosure.

For five images, the pair gives a necessary lower bound. Check
two new shared-scale joint witnesses and retain the best
feasible upper value, including the inherited nominal solution.
The exact model uses the same bounded coupon-rate comparison.
The result concerns the stated correction model and reused
observations. Physical camera calibration, load transfer and
prospective damage inference remain open.
