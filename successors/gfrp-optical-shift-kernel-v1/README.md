# Translated Peano kernels for one stationary DEM_02 distortion

Keep the five archived frames, nominal axial scale, common distortion,
free affine axial corrections, coupon growth band, reading allowance and
independent shift domain. Retain every support from the shared-optics
study. Also consider all equally spaced four-point stencils on the
0.5 mm grid of the common substrip. At the registered relative-shift
seeds, select the stencil with the strongest positive contrast excess
relative to its translation capacity. The seeds select supports only.
Every retained inequality applies over continuous relative shifts.

For four equally spaced points with spacing h, the divided-difference
weights are (−1, 3, −3, 1)/4. The Peano kernel P is a symmetric
unimodal piecewise quadratic supported on a strip of length 3h.
If h''' is the third derivative of the shared correction, its
contribution to the relative contrast is the integral of h''' against
the difference of two translates of P. The absolute integral of this
kernel difference at displacement d≥0 equals twice the central
mass of P on a strip of width d. The sign switches at the midpoint
between translated modes, since P decreases with distance from its
mode. For d≥3h the kernels have disjoint support.

The resulting capacity is 3h²d/8 − d³/24 up to d=h, then
h³/2 − (3h−d)³/48 through d=3h, and h³/2 thereafter. It is
concave. The minimum of tangents at each h/8 increment through
3h is a piecewise-linear upper bound; it includes the predecessor's
two endpoint bounds. Irregular stencils keep their earlier capacity
bound. Exact linear clipping at source knots and tangent switches
gives closed unions that contain all feasible relative shifts.

Couple the ten pair unions using the same five frame shifts. Bisect
the cap at the full admitted shift radius and bisect the centred
radius at the independent-distortion reference cap if a set of
shifts passes. Centering conserves the differences, so twice the
minimum centred radius is the minimum total span of this relaxation.
A passing set satisfies these necessary inequalities. Actual
attainment by a single distortion and physical calibration remain
separate questions.
