# Impose the continuous residual bands in the proposal

The [local-coefficient study](../gfrp-optical-drift-spline-v1.1/README.md)
retains proposals that passed the selected sample inequalities and
missed the continuous strip requirement. Keep its 0.5 mm spline grid.
At the archived full-strip shift vector, constrain every cubic Bernstein
control on each literal interval of the union of image knots and spline
knots. Each control depends linearly on local cubic coefficients.
The convex hull bound enforces the full residual range with the original
reading tolerance. The small proposal margin only protects rational
rounding.

A separate exact evaluation reconstructs the continuous derivatives and
checks the full-strip residual bands against the archived image reader.
Any returned witness improves the sufficient drift bound only
if it beats the inherited independent-image construction. This is a
descriptive successor on the same archived frames.
