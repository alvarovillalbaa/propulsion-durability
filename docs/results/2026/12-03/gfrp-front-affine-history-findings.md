# Shape disagreement across both archived GFRP fatigue phases

On the published 50–100 mm strip, one tilt across both load phases
leaves a **1.43309 mm** minimum worst-case axial mismatch between the
paired GFRP fronts. Each checkpoint pair gets its own optimal vertical
translation. Allowing one tilt per phase reduces the worst mismatch to
**1.39983 mm**. Allowing a different tilt at every checkpoint reduces it
to **1.31515 mm**. These are continuous-profile minimax residuals.
[Carreras et al., Appendix B](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Fit scope | Residual on 50–100 mm, mm | Residual on 55–95 mm, mm | Tilt at +25 mm on the full-window fit, mm |
| --- | ---: | ---: | ---: |
| One tilt for the four 40 Nm pairs | 0.58493 | 0.52484 | 0.50971 |
| One tilt for the four 60 Nm pairs | 1.39983 | 1.26330 | 1.58153 |
| One tilt for all eight pairs | 1.43309 | 1.27129 | 1.51269 |
| A separate tilt for every pair | 1.31515 | 1.19102 | Varies by pair |

The paired images near 150,000 and 600,000 cycles both set the
full-window optimum. The 150,010 and 150,005 cycle pair alone leaves
0.50006 mm after fitting its own translation and tilt. Individual
shape changes also occur within each repeat. The largest adjacent
change in both histories lies between the third and fourth 40 Nm
checkpoints, at 1.91504 mm for DEM_03 and 1.69689 mm for DEM_04.
Those comparisons each span 325,000 cycles. They measure a shape
difference over that interval.
[Method and exact fits](../../../../successors/gfrp-front-affine-history-v1/README.md)

The two previously recalibrated late frames have a 0.25796 mm
residual on the continuous 55–95 mm exported-coordinate strip.
Their earlier projection gave 0.20564–0.24155 mm on a 21-point
calibrated grid with midpoint pitches. Those figures reflect their
respective coordinate systems and sampling. The public catalogue lists
the low-load raw and annotated images. Their download host did not
resolve in this session, so the low-load comparison uses the publisher's
processed coordinates.
[Earlier optical comparison](gfrp-front-shape-findings.md)

The independent audit reopened 29,048 source rows and verified 52
fits, including 86,063 knot residual checks and 104 support lines.
The study replayed byte for byte in a read-only, network-denied
Gitless export. These checks cover geometric equality at the paired
checkpoint ordinals. Transfer to measured optical errors and a
physical crack-growth law remains open.
[Exact certificate](../../../../successors/gfrp-front-affine-history-v1/results/study.json) · [Verification](gfrp-front-affine-history-verification.json)
