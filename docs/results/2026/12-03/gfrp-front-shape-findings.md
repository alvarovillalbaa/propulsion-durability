# GFRP front crossing and affine agreement in calibrated coordinates

After aligning the two archived fronts at the registered centre row,
DEM_04 minus DEM_03 has opposite axial signs at −20 and +20 mm for
all 36 checker-map pairs. The crossing survives independent two-pixel
coordinate boxes on both images. Making one front lie entirely on one
side of the other requires at least **0.28144 mm per front** if each
front may only receive a constant axial translation of the same bounded
magnitude.
[Carreras et al.](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Raw-coordinate treatment | Difference at −20 mm, mm | Difference at +20 mm, mm | Grid distance after the best relative translation and tilt, mm |
| --- | ---: | ---: | ---: |
| Nominal centres and midpoint scale | 1.44522–1.77550 | −2.16577 to −2.04300 | 0.20564–0.24155 |
| One shared two-pixel offset per photo | 1.33987–1.86818 | −2.32742 to −1.87779 | 0.15940–0.31629 |
| Independent two-pixel offsets per raw correspondence | 0.56289–2.63215 | −3.12318 to −1.07399 | 0–1.09506 |

The differences are in the checker map's axial convention, with each
75 mm source row anchored in both axes. Both calibration coordinates
enter the interpolation. The bounds cover the 21-point transverse
grid, all map pairs and the conditional pitch intervals in the two
perturbed cases. The last column bounds the maximum absolute axial
residual after optimizing an affine correction. Its zero lower bound
for independent offsets comes from an outer interval calculation.
[Calibrated comparison](../../../../successors/gfrp-front-shape-v1/README.md) · [Verification](gfrp-front-shape-initial-verification.json)

The follow-up gives an exact independent-offset witness. An allowance
of **0.75 pixels per raw coordinate** still leaves at least **0.01203 mm**
of affine residual in each map pair. An allowance of **1.288638 pixels**
suffices for one pair. Its two realized fronts agree with an affine
difference at all 21 probes. The construction preserves each original
projected transverse knot and uses the midpoint checker pitches. It
has a relative axial slope of about −0.105628 mm per transverse mm
after re-anchoring. Independent forward projection verified all 102
raw knots and the 21 affine equalities.
[Witness method](../../../../successors/gfrp-front-affine-witness-v1/README.md) · [Exact result](../../../../successors/gfrp-front-affine-witness-v1/results/study.json) · [Verification](gfrp-front-affine-witness-verification.json)

Both studies replayed byte for byte in read-only, network-denied Gitless
exports. The results constrain the geometry of these archived fronts
at their respective cycles. The actual spatial correlation of front
reading errors and the full-history growth law remain unresolved.
