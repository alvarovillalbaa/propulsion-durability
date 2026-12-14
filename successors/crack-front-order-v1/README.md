# Spatial crack-front chronology

Compare all 28 checkpoint pairs within each of three GFRP demonstrators.
Use the frozen Carreras et al. Appendix B coordinates on the fixed
0–145 mm transverse span. At every transverse coordinate, ask whether
true crack extension can be nondecreasing with cycle count inside
a symmetric axial allowance around the processed readings.
[Dataset](https://doi.org/10.17632/vbs8kbv9wt.2) ·
[Benchmark article](https://doi.org/10.1016/j.compositesb.2023.110529)

For a spatially varying allowance, the exact minimum radius is half
the largest positive earlier-minus-later difference. Each difference
is affine between any two consecutive knots of the paired curves.
At every knot of the full specimen union, a compatible latent value
is the largest reading up through that date minus the radius. Linear
interpolation of those latent values preserves both the measurement
bands and temporal order over the entire span.

Also test a single axial translation per image, allowed to vary across
images. The difference between two consecutive image corrections must
exceed or equal the largest earlier-minus-later difference in that pair,
even when that largest difference is negative. Sum those signed bounds
along each contiguous chain. Half the largest positive chain sum is
necessary. A forward pass starting at zero and clipping each new
required correction at zero attains this bound after centering its range.

Contrast these radii with corresponding scalar radii at the center,
at the leading extension and for width-mean extension. For adjacent
checkpoints also bound the width on which earlier-minus-later exceeds
twice each registered allowance. Positive width is obtained from
affine crossing positions and rounded outward per segment.

The result is a feasibility certificate for the processed optical
profiles under stated assumptions. Local allowance absorbs axial
disagreement, and the image-translation model tests one constrained
explanation. The analysis uses every reported checkpoint retrospectively.
The latent envelope, crack mechanism, camera error distribution and
between-checkpoint evolution require separate evidence.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
