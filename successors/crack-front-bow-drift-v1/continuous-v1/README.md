# A continuous rate bound for every allowed bow drift

Take the parent study's zero-drift and independent-bow rates
`R0` and `Rind`. A drift limit `d` at conversion `A` changes the
rate of any adjacent corrected contrast by at most `A*d`. With
the bow removed, the same pre-bow contrasts are feasible with
one common bow. Taking maxima and minima in the ordered-pair
functional preserves that Lipschitz bound. Thus the sharp rate
is at least `max(Rind, R0 - A*d)` for every nonnegative `d`.

To test attainment, solve for the exact rate at
`d* = (R0 - Rind)/A`. If one pivot witnesses both `R0` at
zero and `Rind` at `d*`, linear interpolation of the two
histories preserves that pivot's inequalities, the image bounds
and the drift inequalities. It attains the lower bound over the
whole interval. The second history remains feasible at every
larger drift. When `d*=0`, the common history fits the whole
domain. Retain the pivot records and record partial evidence
explicitly if the endpoint construction fails.

This is a post-outcome test of the analytic form suggested by
the [registered point and inverse comparisons](../README.md).
It uses the same 24 sparse fronts, absolute bow cap and two
transverse-shift arms, with no new measurement or tuning.
