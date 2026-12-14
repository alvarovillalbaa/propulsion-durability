# One stationary axial distortion for DEM_02

The axial correction is a common function `h` of the transverse
coordinate in the original image, plus free affine terms per frame.
At relative lateral translation `d`, a pair's common contribution
in the early frame's coordinate is `h(x+d)-h(x)`. The analysis
keeps unit axial scale and the inherited coupon and reading widths.
Let `K` bound the magnitude of `h'''`, in mm⁻².

On the common 55–95 mm substrip a normalized three-point contrast
annihilates affine terms. The difference's second derivative is
bounded by `K |d|`, so the contrast has magnitude at most
`K |d| abs(sum(w*x²))/2`.

A normalized four-point contrast annihilates quadratics. Its
Peano kernel is `P(t) = sum(w*(x-t)_+²)/2`. Triple integration
gives the contrast as the integral of the third derivative
against this compact kernel. The signed divided-difference
orientation makes its mass nonnegative. Translating the same
kernel in the two terms gives an absolute contrast bound of
`K * min(2 integral(P), |d| variation(P))`. The two terms
follow from the triangle inequality and integrating the
translation difference of a function of bounded variation.
Quadratic knot pieces give exact kernel mass and total variation.

The residual tolerance contributes the allowed growth width to
each contrast inequality. Both signs are tested. Finite support
selection only limits the strength of the exclusion. Once selected,
each inequality is solved on the continuous shift domain using
all translated source knots and exact crossing points.

The ten permitted unions are coupled through the same five absolute
shifts. Interval hulls supply difference constraints for pruning;
branching over the disjoint intervals gives the retained status.
The cap search keeps its last certified excluded value and a
passing value for this necessary relaxation. A separate check
at the earlier five-frame alignment uses exact affine widths
where the two shifts are equal and the common function cancels.

Run `run_optics.py seal`, then use its method digest for
`capture`. Use both method and outcome digests for `replay`
and `audit`.
