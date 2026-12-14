# Joint affine contrast bounds for the GFRP reversal

The previous study bounded each image's contrast separately inside each
rectangle of lateral path parameters. This successor calculates the exact
range of each adjacent contrast change with both images on one path.
It preserves the eight 50 N·m observations, their original cycles, the
±5 mm shift limit, the ±4 mm equivalent bow cap and the 2 mm and 10 mm
travel limits in both directions. Zero lateral travel gives the
shared-shift reference. [Previous study](../crack-front-affine-lateral-v1/README.md)

Let s be the smaller endpoint shift, w the total travel, and tᵢ the image's
fractional position on the oriented path. Feasible paths satisfy
−5 ≤ s, 0 ≤ w ≤ W and s + w ≤ 5. At a pair of images the contrast change is
Cⱼ(s + tⱼw) − Cᵢ(s + tᵢw). For this archived piecewise-linear front, each
translated contrast is continuously differentiable and piecewise quadratic
in its shift. The pair change along each polygon edge is also piecewise
quadratic. Its extrema occur at endpoints, knots or stationary points.
Interior stationary points require both individual derivatives to vanish
because tᵢ and tⱼ differ. A flat stationary interval can be followed to a
polygon edge or to a stationary endpoint of the interval while preserving
the value. These candidates cover the full polygon.

For a history that decreases to pivot p and then increases, each adjacent
change before p must be nonpositive after bow correction. Each change after
p must be nonnegative. For each pair, use its joint range and the original
cycle spacing to bound the minimum bow drift needed for that sign. The
largest pair requirement bounds each pivot. The smallest over all pivots
bounds the whole arm. A full bow history for any single admissible path
provides an upper bound. The inherited bound remains available in each arm.
If the endpoints coincide, they certify the exact minimum. Distinct
endpoints retain their full numerical gap.

The audit reconstructs the pair changes from the literal coordinates. It
uses endpoint and midpoint interpolation along the polygon edges and
verifies the axial histories using the original fatigue-cycle spacings.
The result concerns this registration model and archived specimen.
[Published GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_joint.py seal
python3.12 -B run_joint.py capture --freeze-sha256 FREEZE
python3.11 -B run_joint.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_joint.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
