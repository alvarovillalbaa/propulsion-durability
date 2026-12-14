# Affine lateral drift and GFRP crack-front reversal

For the eight DEM_02 images at 50 N·m, how much equivalent axial bow drift
is needed to make the corrected outer-minus-center contrast decrease and
then increase, with no positive ordered reversal, if lateral placement
drifts at a constant rate per fatigue cycle? The underlying contrast, image
cycles, ±5 mm lateral limit and ±4 mm equivalent axial bow cap come from
the [preceding registration study](../crack-front-registration-threshold-v1/README.md).
[Archived GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

Let `s` be the smaller endpoint shift and `w` the total travel. For each
direction, the shift in image `i` is `s + w × tᵢ`, with `tᵢ` the fraction of
the observed cycle span traversed or its complement. The joint domain has
−5 ≤ s ≤ 5, 0 ≤ w ≤ W and s + w ≤ 5. Test both directions for W = 2 and
W = 10 mm. The latter includes all constant-rate paths within
the absolute bound. Axial bow is signed and its change is bounded per
100,000 cycles using consecutive image spacings.

Intersect each rectangle of `(s, w)` with s + w ≤ 5 and take extrema
of the exact measured contrast over each image's projected shift interval.
These independent intervals enlarge the allowed histories. Difference
constraints give a lower bound on the required axial drift for each possible
valley pivot. For any fixed feasible `(s, w)`, the same constraints on
point contrasts give an attaining upper bound. Bisect the rectangle with
the smallest lower bound, stopping at a gap of 0.05 equivalent bow
mm per 100,000 cycles or at 512 splits per arm. Keep the full cover and
positive-cycle certificates or the nonnegative floor for every pivot.
The independent audit reconstructs the clipped polygons and integrates
the literal profiles. Any remaining gap stays visible.

This compares motion models on one archived specimen. Calibration of actual
camera motion, measured kinetic rates and transfer to other material
systems require separate evidence.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_affine.py seal
python3.12 -B run_affine.py capture --freeze-sha256 FREEZE
python3.11 -B run_affine.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_affine.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
