# Smooth axial distortion at nominal scale

This study keeps the DEM_02 first interval, transverse shifts and
allowed growth width from the quadratic-registration study. It fixes
the common axial scale to one and admits a separate twice continuously
differentiable axial correction in each image. The curvature may
vary with transverse position. Its Lipschitz constant is bounded
by the essential supremum of the third derivative, in mm⁻².

For four transverse positions, let the signed divided-difference
weights have positive mass one. Their contrast cancels every
quadratic. If each image's third derivative has magnitude at most
`K`, translation leaves that bound unchanged and the difference
of the corrections has third derivative bounded by `2K`. For
weights `w`, the contrast attributable to both corrections is
at most `K * abs(sum(w * x**3)) / 3`. This follows from the
third divided-difference bound. For Lipschitz second derivatives
it follows by taking the limit of ordinary smooth approximations
on the comparison interval. A residual in a band of width `W`
has contrast at most `W`. The two contributions give a linear
lower inequality on `K`.

The upper construction twice averages the piecewise-linear growth
curve over a symmetric box. If `A'' = growth` and the box half
width is `r`, the relative correction is
`(A(x+2r) - 2 A(x) + A(x-2r))/(4 r²)`. This has continuous
second derivative. Its third derivative is piecewise constant
and exact on the union of the shifted knot grids. Dividing the
correction evenly between images halves the derivative bound.
The cubic residual is checked between knots with Bernstein
coefficients under the convex-hull property. The supported
residual width permits a constant offset to align it with the
inherited growth interval.

The comparison tests geometric compatibility for archived images.
Run `run_smooth.py seal`, then `capture` with the printed
freeze digest. Pass both the freeze and study digests to
`replay` and `audit`.
