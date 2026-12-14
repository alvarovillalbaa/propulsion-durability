# Within-phase timing leaves an asymmetric GFRP shape residual

At 60 Nm, matching DEM_03 to the interpolated DEM_04 history reduces the
worst axial residual from 1.31515 mm to **0.84678 mm** across the 50–100 mm
strip. Matching DEM_04 to DEM_03 leaves **1.28408 mm**. The larger of the
two directional minima improves by 0.03107 mm, or 2.36%, relative to the
comparison that pairs checkpoints by acquisition order.
[Paired-history baseline](gfrp-front-affine-history-findings.md)

| Load | Source → counterpart | Ordinal, 50–100 mm | Retimed, 50–100 mm | Ordinal, 55–95 mm | Retimed, 55–95 mm |
| --- | --- | ---: | ---: | ---: | ---: |
| 40 Nm | DEM_03 → DEM_04 | 0.50447 | 0.50447 | 0.50447 | 0.50447 |
| 40 Nm | DEM_04 → DEM_03 | 0.50447 | 0.33945 | 0.50447 | 0.26633 |
| 60 Nm | DEM_03 → DEM_04 | 1.31515 | 0.84678 | 1.19102 | 0.78682 |
| 60 Nm | DEM_04 → DEM_03 | 1.31515 | 1.28408 | 1.19102 | 1.19102 |

Values are minimum worst absolute axial residuals in millimetres. Each
match has its own axial offset and transverse tilt. Retiming uses
linear interpolation in the archived cycle coordinate between consecutive
checkpoints in the same load phase. In all eight comparisons, the
unconstrained lower bound is attained with matched times at least one cycle
apart in increasing order. In three comparisons, attaining that bound
with ordered times requires choosing different times from the recorded
independent minimizers.
[Frozen method](../../../../successors/gfrp-front-retiming-v1/README.md)

The first 60 Nm profile of DEM_04, at 490,578 cycles, determines the
1.28408 mm minimum on the wider strip. Its best DEM_03 match is the first
available 60 Nm profile, at 490,366 cycles. This is the boundary of the
modeled observation interval. On the inner strip, that same reverse
comparison retains the 1.19102 mm ordinal residual.

The bounds use the 16 publisher-processed profiles. They apply to the
declared interpolation and two independently chosen directional time
maps. Earlier times in the target phase, any within-interval departures
from linear interpolation, a reciprocal timing map and transfer to
calibrated optical error remain untested.
[Carreras et al., Appendix B](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

An independent audit rebuilt the geometry from 29,048 archived rows and
checked 96 exact interval optima, 176,429 knot evaluations and 32 ordered
matches. Python 3.11 reproduced the archived outcome byte for byte and
Python 3.12 audited the certificates in a network-denied Gitless export.
[Exact result](../../../../successors/gfrp-front-retiming-v1/results/study.json) · [Verification](gfrp-front-retiming-verification.json)
