# Lateral motion with variable timing in the GFRP comparison

Retain the eight DEM_02 images, the ±5 mm absolute lateral shift cap,
the 2 mm and 10 mm total travel limits and the ±4 mm equivalent axial
bow cap. The previous study constrained lateral motion to one constant
rate. This study allows monotone lateral motion at a variable rate.
Test local rates capped at 2, 10 and 100 times the travel budget divided
by the full observed cycle span. Include one arm with no local cap.
[Wind-energy GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Prior affine proof](../crack-front-joint-affine-v1/README.md)

For any two images, the largest admissible change in shift is the
smaller of the total travel budget and the local rate cap times the pair's
cycle spacing. The pair projection is exact. Any pair of shifts in that
projection can be extended by a constant path before and after the pair
and a linear path through the pair. Compute both extrema of the contrast
difference on that projection, preserving the direction of motion.

For each possible valley pivot, use every pair lying wholly on one side
of the pivot. A decrease after the pivot or an increase before it must
be offset by the axial bow contribution. The minimum required change
in that contribution divided by the pair's cycle spacing bounds the
drift. If the needed contribution exceeds twice the absolute bow cap,
the pivot is excluded. The smallest remaining pivot bound is a lower
bound for the arm. Nearby and distant pairs use the same bow and shift
units. Pair extrema may require different full paths.

To attain an upper bound, extend every minimizing and maximizing pair
to a full constant, linear, constant path, and solve the axial graph on
each path. Include the earlier affine witness. The audit independently
integrates the archived fronts and checks the state trajectory at the
attained endpoint. Coincident bounds establish the exact conditional
minimum. These rates describe allowable image registration choices.
Actual image motion and material transfer require separate evidence.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_monotone.py seal
python3.12 -B run_monotone.py capture --freeze-sha256 FREEZE
python3.11 -B run_monotone.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_monotone.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
