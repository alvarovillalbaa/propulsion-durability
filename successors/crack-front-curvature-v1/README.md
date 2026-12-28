# GFRP growth order under bounded axial curvature

The [preceding band study](../crack-front-band-growth-v1/README.md)
shows an outer-to-center change in projected delamination growth
in both nominal 40 N·m repeats. It cancels independent offsets and
tilts exactly. Use the same 24 detected fronts and the same bands
to find how much unmeasured curvature in each image would allow a
history without an outer-dominant interval followed by a
center-dominant interval.
[Versioned GFRP data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

## The curvature budget

The signed contrast integrates an aligned front over 5–140 mm.
It gives weight +1 to the two outer quarters and −1 to the center
half, so the span L is 135 mm. The affine contribution to this
integral is zero. For an axial error e with absolutely continuous
first derivative and |e″| ≤ k, integrate its Taylor remainder to
get the error integral as the integral of e″(t) K(t). Here K(t)
is the contrast of the positive-part hinge (y−t)₊. The kernel is
even about the span midpoint. In centered coordinates with
half-width a, it equals (a−t)²/2−(a/2−t)² for 0 ≤ t ≤ a/2
and (a−t)²/2 for a/2 ≤ t ≤ a. Both pieces are nonnegative and
their reflection covers the span. Thus its integral is L³/32
and a constant second derivative ±k attains either error bound.
[Peano kernel reference](https://www.math.auckland.ac.nz/~waldron/Preprints/Peano/peano.html)

Express the uncertainty in mm as the equivalent quadratic bow
b = k L²/8. This is the center-to-end displacement of a
constant-curvature error relative to its center tangent. It gives
a contrast uncertainty of ±bL/4 per image and ±bL/2 per two-image
change. Independent translations through ±5 mm generate a closed
range of uncorrected contrasts by continuity. Each corrected
image can therefore attain its entire uncorrected interval
expanded by bL/4. The comparison also keeps a zero-shift arm.

## Sharp history thresholds

An outer-dominant interval is a strict increase in the contrast
between successive checkpoints. A center-dominant interval is
a strict decrease. A sequence with no increase followed later
by a decrease must be weakly nonincreasing up to some checkpoint
and then weakly nondecreasing. Take the start of the first strict
increase as the pivot, or the final checkpoint if there is no
strict increase.

For a given pivot, impose the weak order from the pivot to
the earlier and later ends. For each ordered pair i before j
in either outward chain, feasibility requires the lower
contrast at i to be at most the upper contrast at j after
widening. These inequalities are sufficient. Walking outward
and carrying the maximum encountered lower bound gives the
componentwise smallest feasible contrasts. The smallest bow
for the pivot is the largest positive uncorrected difference
between such a lower and upper bound divided by L/2.
Minimizing over all pivots gives the exact bow at which a history
without the observed direction of change becomes possible.
The chronological and reverse chronological chains give
the two single-sign controls.

Every pivot threshold retains its conflicting pair when positive.
Each winning history retains the projected uncorrected contrast
and the constant curvature that completes it. Transverse bracket
endpoints witness that the uncorrected target is attainable by an
intermediate shift. The two per-image errors remain independent.
A separate audit reconstructs the spatial shift extrema by exact
piecewise integration and midpoint interpolation and checks the
witnesses by propagating lower bounds along each outward chain.

The inversion concerns the recorded checkpoint intervals. Moment
amplitude, damage history and specimens are confounded. Camera
curvature is unmeasured, and the bounds concern projected fronts
within the common span.

    python3 -B -m unittest discover -s tests
    python3 -B run.py seal
    python3 -B run.py capture --freeze-sha256 FREEZE
    python3 -B run.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
    python3 -B audit.py --freeze-sha256 FREEZE --study-sha256 STUDY

Seal and capture apply to a fresh version only. Replay and audit
are read-only. Preserve any first failure with its attempt marker.
