# The measured crack fronts advanced across the full observed span

All **84 within-specimen checkpoint pairs** had positive extension across
the entire 0–145 mm transverse span under piecewise-affine interpolation.
The minimum correction for nondecreasing extension was zero for all
three demonstrators. The closest pair still advanced 0.5704 mm at its
least advancing position. The one-translation-per-image model also
required zero correction. [Frozen protocol](../../../../successors/crack-front-order-v1/protocol.json) ·
[Exact pairwise results](../../../../successors/crack-front-order-v1/results/study.json)

| Specimen | Closest pair, cycles | Least advancing position (mm) | Minimum advance (mm) | Axial perturbation radius preserving order (mm, approximate) |
|---|---:|---:|---:|---:|
| DEM_02 | 682 → 932 | 0.816 | 0.5704 | 0.2852 |
| DEM_03 | 150,010 → 475,010 | 73.129 | 0.9035 | 0.4518 |
| DEM_04 | 550,578 → 600,578 | 0 | 1.1544 | 0.5772 |

The last column is a sensitivity derived from the recorded minimum
advance. Two independent axial perturbations of size at most `e`
can reduce a pair's advance by at most `2e`. At half the minimum
advance, one point can reach equality. A larger perturbation can
reverse the order there. At an assumed ±0.25 mm axial error per
image, all 21 consecutive pairs retain order across the width.
At ±0.50 mm, 18 of 21 do. At ±1.00 mm, 12 of 21 do.
These radii concern axial error at fixed transverse coordinates.

The center, maximum extension and width-mean extension were also
nondecreasing. The spatial check tests whether this holds everywhere
at corresponding transverse positions. It found zero observed
retreating width in every consecutive pair. Independent Decimal
decoding and interpolation on the union of a specimen's knots gave
the same controlling extrema as the pairwise computation.

The results use 24 processed optical detections from three GFRP
demonstrators at unevenly spaced cycle counts. Short advances and
arrests between detections, physical correspondence of optical
features, and the actual error of the image pipeline remain open.
Calibrated repeat captures at the same cycles would let an
instrument tolerance be compared with the reported margins.
[Benchmark article](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Published coordinates](https://doi.org/10.17632/vbs8kbv9wt.2) ·
[Verification](crack-front-order-verification.json)
