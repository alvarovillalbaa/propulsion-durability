# Sharp ordered growth margins from the archived GFRP fronts

Use the [AE-05 curvature study](../crack-front-curvature-v1/README.md)
for the independently attainable contrast interval at each
checkpoint. Keep all 24 detected fronts, both camera-shift
arms and the 135 mm span. Expand every interval by ±33.75 mm²
per mm of allowed axial bow. A positive contrast change means
outer-quarter growth exceeds center-half growth. A negative
change means center-half growth dominates.
[Published benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For each history, find the greatest nonnegative margin for
which an adjacent positive change reaches that margin and a
later adjacent negative change has at least that magnitude.
Minimize over all admissible histories. Report this sharp value
for changes in mm² and for rates in mm² per 100,000 cycles.
The two metrics have different time weights.

A history can avoid an ordered pair strictly above a proposed
margin if it has an index such that earlier increases and later
decreases are each at most that margin. The first earlier-
direction excess can serve as the index, or use the final
checkpoint when no increase exceeds the margin. Starting at
the index, each outward step bounds the next value from below
by the prior value minus the margin times the step weight.
Along an outward path, a starting lower endpoint must fit
below the destination upper endpoint plus the margin times
the intervening path length. These pair inequalities suffice
by propagating the smallest permitted value in each direction.

Each such constraint gives an affine minimum margin in bow
for one branch. The maximum of those constraints and zero is
the branch margin. The smallest branch margin gives the exact
envelope. Intersect all candidate affine functions over 0–8 mm
to keep every switch of the envelope. Retain attained histories
at the registered bow values. The zero crossing reproduces the
earlier reversal threshold. The audit uses least-value propagation
and tests an infinitesimal reduction of each positive margin.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_strength.py replay --freeze-sha256 <freeze-pin> --study-sha256 <study-pin>
python3.12 -B audit_strength.py --freeze-sha256 <freeze-pin> --study-sha256 <study-pin>
```

The measured input is projected front geometry at sparse
checkpoints. The bounds concern a change in spatial dominance.
They give neither an absolute crack extension rate nor a
fracture-energy law. Camera calibration, between-checkpoint
behavior and transfer to a rotor component remain open.
