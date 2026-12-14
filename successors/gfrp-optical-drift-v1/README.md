# Temporal optical drift in the five DEM_02 frames

The [translated-kernel study](../gfrp-optical-shift-kernel-v1/README.md)
excludes a stationary correction up to a third-derivative cap. Allow a
separate quadratic axial correction on each frame and retain the same
nominal scale, independent ±5 mm lateral translations, coupon rate band
and reading tolerance. Reuse all 159 of its four-point supports. They
annihilate every quadratic, so that degree of frame-to-frame change
can be arbitrary. The three-point supports do not have this invariance.

Write the higher-order correction as $h(z+s_i)+r_i(z)$ in the registered
coordinate $z$, with frame shift $s_i$. The stationary component has
$|h'''|\le K$. A drift rate $D$ per 1,000 cycles requires
$|r_j'''(z)-r_i'''(z)|\le D(n_j-n_i)/1000$. This constrains the
third derivative of the difference at the same transverse coordinate.
It allows an arbitrary common component of the residual functions.
If the modeled drift is admitted at the archived frames, linear
interpolation in cycle count extends its bound between frames.

For each normalized contrast let $P$ denote its nonnegative Peano
kernel and $T(d)$ the bound on the integral of the absolute difference
of two translates, at $d=s_j-s_i$. The contrast capacity added by
these corrections is $K T(d)+D(n_j-n_i)\int P/1000$. The added drift
term is constant in $d$. It can be included in the existing exact
piecewise-affine shift clipping. Couple the ten relative shift unions
through one set of five absolute shifts.

Search the stationary cap with zero third-derivative drift. Also
search the drift allowance for zero, half and all of the predecessor's
excluded stationary cap. A passing shift vector proves the necessary
test passes. It supplies no correction function. Separately, use
the [full-strip independent-image witness](../gfrp-joint-smooth-registration-v1/README.md)
with $h=0$. Its checked pair third-derivative bounds, divided by
elapsed cycle count, give a sufficient drift allowance with consistent
readings in all five frames. The new lower and upper ends apply to
that model and these images. They leave actual calibration and
material-versus-optics attribution open.
