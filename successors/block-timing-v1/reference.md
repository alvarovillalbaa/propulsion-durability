# Timing constraints and exact finite proofs

Last updated: 2026-11-20

Inputs are the immutable two numeric files from
[delamination-block-v1](../delamination-block-v1/README.md), with every signed
numeric cell retained, and the earlier
[selected-methods review](../delamination-methods-v1/README.md). The latter's
[typed Table A.2](../delamination-methods-v1/schedule.json) and its one-assessor
preprint/source-access limitations remain unchanged. No new external source
was acquired or independently reviewed for this successor.

If the last cycle assigned to observed block j is Bj, the adjacent source
labels imply lastNj <= Bj <= firstN(j+1)-1. These boxes are finite, ordered
and disjoint. They describe an authored integer-counter convention; source
labels alone do not authenticate physical switching or image latency.

For internal full blocks, define nominal durations Lj and cumulative nominal
positions Pj. At a uniform integer allowance delta, |Bj-B(j-1)-Lj| <= delta.
After translation yj=Bj-Pj, each yj lies in [lj,uj] and adjacent y values
differ by at most delta. Necessity gives li-uj <= delta*|i-j| for every pair.
Conversely yj=max_i(li-delta*|i-j|) is delta-Lipschitz, above each lower bound,
and below every upper bound when those inequalities hold. Thus the maximum
nonnegative pairwise ceiling is the exact minimum integer allowance. Ordered
source boxes enforce strictly positive internal durations. No initial clock
origin or final complete-block endpoint is needed.

The primary solver uses interval propagation/binary search, not this pairwise
formula. Feasible integer intervals have no holes. Forward and backward
reachable intervals intersect to give sharp single-boundary ranges. Joining
a feasible prefix, one permitted edge and a feasible suffix gives each sharp
internal occupancy range. Full endpoint paths demonstrate attainment. The
first/last occupancy is clipped to the recorded window, never presented as
the full physical duration.

For A=firstN and Z=lastN, let gamma_j be the constant reported rounded
Gmax/Gc target assigned to block j. The declared functional over (A,Z] is
sum_j gamma_j*(B_j-B_(j-1)), with B0=A and Bm=Z. Equivalently it is
gamma_m*Z-gamma_1*A+sum_j((gamma_j-gamma_(j+1))*Bj). Unconstrained box
extrema select coefficient-dependent endpoints. At the minimum duration
allowance, complete integer layered dynamic programming supplies exact
minimum/maximum values and paths. Separate reverse optimization and every
Bellman recurrence, state, edge and predecessor are checked.

This functional has units of cycles times a dimensionless target ratio. It
is not energy, crack-driving work, damage or a measured load integral. Real
controller transients and load traces were not admitted; the earlier manuscript
review explicitly reports finite controller settling. Two repetitions do not
become thousands of independent specimens. Timing compatibility does not
diagnose physical delays, resolve metrology, reproduce the author fatigue
model or validate a physical growth law. Earlier clock conflicts, source
coordinates, native negatives and first outcomes remain unchanged.
