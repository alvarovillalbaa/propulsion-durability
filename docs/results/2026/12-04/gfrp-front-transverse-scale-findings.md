# GFRP front mismatch with independent transverse shift and scale error

The two archived glass-fibre composite histories retain at least
**0.48779 mm** of axial mismatch on the **50–100 mm** strip when each
specimen can shift by **±5 mm** and rescale transversely by **±5%**.
Both errors are allowed to differ between specimens and are fixed
through the two load phases. Explaining the mismatch by bounded
axial errors requires at least **0.243895 mm per processed frame**.
The [source archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
provides the processed fronts of the composite fatigue benchmark.

| Scale halfwidth per specimen | History lower bound, 50–100 mm | History lower bound, 55–95 mm |
|---:|---:|---:|
| 0% | 0.60974 mm | 0.50212 mm |
| 1% | 0.56412 mm | 0.46480 mm |
| 2.5% | 0.53401 mm | 0.43940 mm |
| 5% | 0.48779 mm | 0.39142 mm |

These are downward-rounded lower bounds. The certified lower bound on
the wider strip weakens by about **0.122 mm** between zero and ±5%
scale error. For that strip the earlier zero-scale fit still gives
an admissible upper bound of **0.82956 mm**. The resulting interval
quantifies what the archived profiles require under this model.

The scale is anchored at 75 mm. Each of the 2,587 inherited shift
rectangles is extended over both complete scale intervals. At each
three-point support, the archived profile changes slope only when a
transformed sample crosses a published knot. The proof bounds the
chord using the intersections of those lines and the cell edges.
The clock-independent lower bound uses the endpoint profiles that
straddle the load transition. It allows a stationary axial distortion
and a separate affine correction at each matched instant.

The independent audit reads the 29,048 archived profile rows and checks
10,348 shift-scale cell bounds across the eight comparisons. The
network-denied replay reproduces the captured result byte for byte.

The repository's 17 unit tests, original pilot and main replays,
policy replay, report reproduction, and all 15 archived FND-01
envelopes passed. The committed native baseline also replayed in a
temporary Gitless export with networking denied.

The scale and shift allowances describe a sensitivity study. Actual
optical calibration, phase-dependent camera motion and a material
fatigue-life law require separate evidence.

[Protocol](../../../../successors/gfrp-front-transverse-scale-v1/protocol.json) ·
[Exact output](../../../../successors/gfrp-front-transverse-scale-v1/results/study.json) ·
[Verification](gfrp-front-transverse-scale-verification.json)
