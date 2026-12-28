# Shared-location sensitivity along the published GFRP crack front

This successor keeps the two registered images, six late-frame checker
maps per image, 51 sampled locations, two-pixel box and 75 mm reference
from the [initial study](../gfrp-front-projection-v1/README.md).
It tightens the enclosure of each pairwise map difference by evaluating
both maps at one possible raw position at a time.

For axial maps `N_i/D_i` and `N_j/D_j`, form the quadratic numerator
`N_i D_j - N_j D_i` in coordinates centred at the raw position. Bound
its polynomial terms over the two-pixel box and divide by the positive
product of the two linear denominators. For the translated profile,
subtract the enclosure of the same pair at 75 mm. Allow the raw
positions at the sample and reference to vary independently in their
respective boxes. The reference itself has exactly zero aligned spread.
Take the maximum absolute pairwise difference and propagate the previous
positive nominal-width pitch interval. Arithmetic uses exact fractions.

The audit reconstructs the quadratic coefficients from symmetric point
evaluations and checks the denominator ranges at the corners. The
enclosures describe map sensitivity on this sample under the retained
image correspondence and width assumptions.
