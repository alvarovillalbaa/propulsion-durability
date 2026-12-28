# Minimum tilt drift between the two GFRP load phases

This analysis retains the same two GFRP demonstrators, load phases and
50–100 mm strip as the static relative-tilt study. Each phase has one
relative edge tilt `h`, implemented as `h*(y-75)/25` on all that phase's
DEM_04 images. Each frame can also receive a constant axial correction
of magnitude at most `e`. The objective is the absolute change in `h`
between phases at each allowed `e`.

In each phase one measured pair forces a chronological orientation over
the entire registered range of `e`. Its nonaffine difference rules out
coincident latent fronts after a relative tilt and pair of constant shifts.
The opposite orientation exceeds the allowed translation even at the
largest `e` in the range. For the remaining orientation, each source knot
gives a strict affine inequality in `h` and `e`. The lower-load pair puts
a lower bound `L(e)` on its tilt and the higher-load pair puts an upper
bound `U(e)` on its tilt. Across the range, `L(e) >= U(e)`. Their difference
is a lower bound on the required tilt change, independently of the clocks.

For the upper certificate, the common clock and both frame orders come
from the pinned static-tilt fit. At each endpoint of an affine segment,
the corresponding boundary tilt has full-phase chain discrepancy at
most `2e`. Convexity yields the same bound between the endpoints. Each
phase has one interior tilt that fits its whole order with zero per-image
translation. Moving toward these interior tilts by any positive fraction
makes every ordered comparison strict. This produces witnesses arbitrarily
close to the tilt-change infimum, with the same clock for both phases.

The final endpoint is the shared static-tilt infimum from the preceding
study. Zero drift requires translation strictly above that endpoint.
The recorded audit redecodes the source and checks all affine segments
and attaining examples. This is a geometric compatibility frontier.
Camera calibration, physical drift and predictive growth remain separate
measurements.
