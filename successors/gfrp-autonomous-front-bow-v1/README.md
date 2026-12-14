# Static quadratic registration of the two GFRP load phases

This analysis retains the same two GFRP specimens and phase-separated
crack-front records over 50–100 mm. The relative axial correction to
DEM_04 is `h*u+q*u^2`, with `u=(y-75)/25`. The odd term is tilt and
the even term is the common edge bow. Both are fixed across all images.
Each image can also have one constant axial translation of bounded
magnitude. The study brackets the least absolute `q` at three translation
allowances, including zero and ±25 µm. The search covers both bow signs
within a four-millimetre edge envelope.

Two crossing pairs from the preceding proof give necessary inequalities
for each of their four possible temporal orders. A tied time requires a
spatially constant corrected difference, which these piecewise-affine
source differences exclude for every quadratic correction. For each
strict orientation the measured knots give affine inequalities in `h,q`.
Eliminating `h` exactly gives a bound on `q`. Each limiting elimination
inequality retains its source knot or two source knots and exact weights.
This lower certificate admits arbitrary separate clocks for the phases.

The upper certificate retains the previous shared clock. At a candidate
tilt and bow it evaluates every full adjacent-frame comparison, including
stationary points inside source segments. The largest sum across adjacent
comparisons is the strict chain demand on the translations. A violating
chain generates another affine constraint by holding its maximizing
transverse positions fixed. The refined candidate supplies a continuous
strip witness when all chain demands are inside the registered bound.
The independent audit directly verifies the weighted lower inequalities
and recomputes the extrema and witness inequalities from the source.

These are deterministic geometric compatibility brackets. Camera
calibration, the physical origin of specimen differences, and prospective
growth prediction still require separate evidence.
